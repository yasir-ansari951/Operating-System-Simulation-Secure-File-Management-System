"""Professional PySide6 dark UI for the safe ransomware simulation system.

This module intentionally contains no Tkinter, CustomTkinter, or Gradio code.
All encryption/decryption behavior remains in the safety-reviewed backend
modules and continues to be sandbox-confined.
"""
from __future__ import annotations

from typing import Dict, List, Optional

from PySide6.QtCore import Qt, QThread, QTimer, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication,
    QAbstractItemView,
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QDialog,
    QFileDialog,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QRadioButton,
    QScrollArea,
    QSizePolicy,
    QSplitter,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

try:
    from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
except Exception:  # pragma: no cover - only used when matplotlib Qt backend unavailable
    FigureCanvas = None

import authentication
import database
from control_panel import ControlPanelService
from config import (
    APP_NAME,
    APP_VERSION,
    DEFAULT_ADMIN_PASSWORD,
    DEFAULT_ADMIN_USERNAME,
    EDUCATIONAL_WARNING,
    ROLES,
    SUPPORTED_EXTENSIONS,
    WORKFLOW_STAGES,
)
from decryption import DecryptionSimulationError, SafeDecryptor
from encryption import EncryptionSimulationError, SafeEncryptor
from key_vault import KeyVault, VaultError
from reports import ReportGenerator
import statistics as app_statistics
from user_management import UserManager
from utils import (
    format_duration,
    get_total_encrypted_files,
    get_total_supported_files,
    load_sandbox_path,
    save_sandbox_path,
)


DARK_STYLE = """
* {
    font-family: "Segoe UI", "Inter", "Arial";
    font-size: 10pt;
}
QMainWindow, QDialog, QWidget {
    background: #0B1120;
    color: #E5E7EB;
}
#Sidebar {
    background: #050816;
    border-right: 1px solid #1F2937;
}
#BrandTitle {
    color: #F8FAFC;
    font-size: 20px;
    font-weight: 800;
    letter-spacing: 1px;
}
#BrandSubTitle {
    color: #7DD3FC;
    font-size: 11px;
    font-weight: 600;
}
#PageTitle {
    color: #F8FAFC;
    font-size: 24px;
    font-weight: 800;
}
#PageSubtitle {
    color: #94A3B8;
    font-size: 12px;
}
#WarningBanner {
    background: #2A1808;
    color: #FDBA74;
    border: 1px solid #9A3412;
    border-radius: 12px;
    padding: 12px;
    font-weight: 700;
}
#Card {
    background: #111827;
    border: 1px solid #253044;
    border-radius: 16px;
}
#CardTitle {
    color: #94A3B8;
    font-size: 11px;
    font-weight: 700;
}
#CardValue {
    color: #F8FAFC;
    font-size: 28px;
    font-weight: 900;
}
#AccentLine {
    background: #38BDF8;
    border-radius: 2px;
}
QPushButton {
    background: #1E293B;
    color: #E5E7EB;
    border: 1px solid #334155;
    border-radius: 10px;
    padding: 9px 14px;
    font-weight: 700;
}
QPushButton:hover {
    background: #263449;
    border-color: #38BDF8;
}
QPushButton:pressed {
    background: #0F172A;
}
QPushButton:disabled {
    background: #111827;
    color: #64748B;
    border-color: #1F2937;
}
QPushButton#PrimaryButton {
    background: #0284C7;
    color: white;
    border-color: #0EA5E9;
}
QPushButton#PrimaryButton:hover {
    background: #0369A1;
}
QPushButton#DangerButton {
    background: #991B1B;
    border-color: #EF4444;
    color: white;
}
QPushButton#NavButton {
    background: transparent;
    border: 1px solid transparent;
    border-radius: 12px;
    padding: 12px 14px;
    text-align: left;
    color: #CBD5E1;
    font-weight: 800;
}
QPushButton#NavButton:hover {
    background: #111827;
    border-color: #1F2937;
    color: #F8FAFC;
}
QPushButton#NavButton[active="true"] {
    background: #082F49;
    border-color: #0EA5E9;
    color: #E0F2FE;
}
QGroupBox {
    background: #111827;
    border: 1px solid #253044;
    border-radius: 14px;
    margin-top: 16px;
    padding: 14px;
    font-weight: 800;
    color: #E2E8F0;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 14px;
    padding: 0 6px;
    color: #93C5FD;
}
QLineEdit, QTextEdit, QComboBox {
    background: #0F172A;
    color: #E5E7EB;
    border: 1px solid #334155;
    border-radius: 10px;
    padding: 8px;
    selection-background-color: #0EA5E9;
}
QLineEdit:focus, QTextEdit:focus, QComboBox:focus {
    border-color: #38BDF8;
}
QComboBox::drop-down {
    border: none;
    width: 24px;
}
QComboBox QAbstractItemView {
    background: #0F172A;
    color: #E5E7EB;
    selection-background-color: #0EA5E9;
    border: 1px solid #334155;
}
QRadioButton, QCheckBox {
    color: #D1D5DB;
    spacing: 8px;
    padding: 3px;
}
QProgressBar {
    background: #111827;
    color: #F8FAFC;
    border: 1px solid #334155;
    border-radius: 10px;
    text-align: center;
    height: 18px;
}
QProgressBar::chunk {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #06B6D4, stop:1 #22C55E);
    border-radius: 9px;
}
QTableWidget {
    background: #0F172A;
    alternate-background-color: #111827;
    color: #E5E7EB;
    border: 1px solid #253044;
    border-radius: 12px;
    gridline-color: #253044;
    selection-background-color: #075985;
    selection-color: #F8FAFC;
}
QHeaderView::section {
    background: #111827;
    color: #93C5FD;
    border: 0;
    border-right: 1px solid #253044;
    border-bottom: 1px solid #253044;
    padding: 8px;
    font-weight: 800;
}
QScrollArea {
    border: none;
    background: #0B1120;
}
QSplitter::handle {
    background: #253044;
}
#MiniTaskBar {
    background: #050816;
    border-top: 1px solid #1F2937;
}
#TaskPill {
    background: #111827;
    color: #CBD5E1;
    border: 1px solid #253044;
    border-radius: 10px;
    padding: 6px 10px;
    font-weight: 800;
}
#TaskPillHealthy {
    background: #052E2B;
    color: #A7F3D0;
    border: 1px solid #047857;
    border-radius: 10px;
    padding: 6px 10px;
    font-weight: 800;
}
#TaskPillWarn {
    background: #2A1808;
    color: #FDBA74;
    border: 1px solid #9A3412;
    border-radius: 10px;
    padding: 6px 10px;
    font-weight: 800;
}
QStatusBar {
    background: #050816;
    color: #94A3B8;
    border-top: 1px solid #1F2937;
}
"""


def apply_dark_matplotlib(fig) -> None:
    """Restyle generated matplotlib figures so they fit the dark Qt UI."""
    fig.patch.set_facecolor("#111827")
    for ax in fig.axes:
        ax.set_facecolor("#111827")
        ax.title.set_color("#F8FAFC")
        ax.xaxis.label.set_color("#CBD5E1")
        ax.yaxis.label.set_color("#CBD5E1")
        ax.tick_params(colors="#CBD5E1")
        for spine in ax.spines.values():
            spine.set_color("#334155")
        legend = ax.get_legend()
        if legend:
            legend.get_frame().set_facecolor("#0F172A")
            legend.get_frame().set_edgecolor("#334155")
            for text in legend.get_texts():
                text.set_color("#E5E7EB")


class EncryptionWorker(QThread):
    progress = Signal(int)
    stage = Signal(str, int)
    log = Signal(str)
    completed = Signal(dict)
    failed = Signal(str, str)

    def __init__(self, sandbox, username: str, filter_mode: str, selected: List[str]):
        super().__init__()
        self.sandbox = sandbox
        self.username = username
        self.filter_mode = filter_mode
        self.selected = selected

    def run(self) -> None:
        try:
            result = SafeEncryptor(self.sandbox, username=self.username).encrypt_files(
                filter_mode=self.filter_mode,
                selected_extensions=self.selected,
                exclude_extensions=self.selected,
                progress_callback=lambda done, total, _name: self.progress.emit(int(done / total * 100) if total else 0),
                stage_callback=lambda name, pct: self.stage.emit(name, pct),
                log_callback=lambda message: self.log.emit(message),
            )
            self.completed.emit(result)
        except EncryptionSimulationError as exc:
            self.failed.emit("Simulation skipped", str(exc))
        except Exception as exc:
            self.failed.emit("Encryption error", str(exc))


class DecryptionWorker(QThread):
    progress = Signal(int)
    stage = Signal(str, int)
    log = Signal(str)
    completed = Signal(dict)
    failed = Signal(str, str)

    def __init__(self, sandbox, username: str, key_text: str, password: str, key_identifier: Optional[str]):
        super().__init__()
        self.sandbox = sandbox
        self.username = username
        self.key_text = key_text
        self.password = password
        self.key_identifier = key_identifier

    def run(self) -> None:
        try:
            result = SafeDecryptor(self.sandbox, username=self.username).decrypt_files(
                key_text=self.key_text,
                password=self.password,
                key_identifier=self.key_identifier,
                progress_callback=lambda done, total, _name: self.progress.emit(int(done / total * 100) if total else 0),
                stage_callback=lambda name, pct: self.stage.emit(name, pct),
                log_callback=lambda message: self.log.emit(message),
            )
            self.completed.emit(result)
        except DecryptionSimulationError as exc:
            self.failed.emit("Recovery failed", str(exc))
        except Exception as exc:
            self.failed.emit("Decryption error", str(exc))


class LoginDialog(QDialog):
    """Dark themed PySide6 login dialog."""

    def __init__(self):
        super().__init__()
        self.user: Optional[Dict] = None
        self.setWindowTitle("Login - Safe Simulation")
        self.setMinimumWidth(560)
        self.setStyleSheet(DARK_STYLE)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 28, 28, 28)
        layout.setSpacing(14)

        title = QLabel(APP_NAME)
        title.setObjectName("PageTitle")
        title.setWordWrap(True)
        layout.addWidget(title)

        warning = QLabel(EDUCATIONAL_WARNING)
        warning.setObjectName("WarningBanner")
        warning.setWordWrap(True)
        layout.addWidget(warning)

        form = QGroupBox("Authorized Lab Login")
        form_layout = QGridLayout(form)
        form_layout.setSpacing(10)
        self.username_edit = QLineEdit(DEFAULT_ADMIN_USERNAME)
        self.password_edit = QLineEdit()
        self.password_edit.setEchoMode(QLineEdit.Password)
        self.password_edit.returnPressed.connect(self._login)
        form_layout.addWidget(QLabel("Username"), 0, 0)
        form_layout.addWidget(self.username_edit, 0, 1)
        form_layout.addWidget(QLabel("Password"), 1, 0)
        form_layout.addWidget(self.password_edit, 1, 1)
        layout.addWidget(form)

        hint = QLabel(f"Initial lab account: {DEFAULT_ADMIN_USERNAME} / {DEFAULT_ADMIN_PASSWORD} — change after first login.")
        hint.setObjectName("PageSubtitle")
        hint.setWordWrap(True)
        layout.addWidget(hint)

        buttons = QHBoxLayout()
        buttons.addStretch(1)
        exit_btn = QPushButton("Exit")
        exit_btn.clicked.connect(self.reject)
        login_btn = QPushButton("Login")
        login_btn.setObjectName("PrimaryButton")
        login_btn.clicked.connect(self._login)
        buttons.addWidget(exit_btn)
        buttons.addWidget(login_btn)
        layout.addLayout(buttons)
        self.password_edit.setFocus()

    def _login(self) -> None:
        try:
            self.user = authentication.authenticate(self.username_edit.text(), self.password_edit.text())
            self.accept()
        except authentication.AuthenticationError as exc:
            QMessageBox.critical(self, "Login failed", str(exc))


class SafeRansomwareMainWindow(QMainWindow):
    """Professional dark PySide6 main window."""

    NAV_ITEMS = [
        ("home", "🏠  Dashboard"),
        ("encrypt", "🔐  Encrypt"),
        ("decrypt", "🔓  Recover"),
        ("users", "👥  Users"),
        ("vault", "🗄️  Vault"),
        ("reports", "📄  Reports"),
        ("logs", "📜  Logs"),
        ("control_panel", "🖥️  Control Panel"),
        ("settings", "⚙️  Settings"),
    ]

    def __init__(self, user: Dict):
        super().__init__()
        self.user = user
        self.current_sandbox = load_sandbox_path()
        self.vault = KeyVault()
        self.reporter = ReportGenerator()
        self.control_panel = ControlPanelService()
        self.active_tasks: Dict[str, str] = {}
        self.nav_buttons: Dict[str, QPushButton] = {}
        self.active_page = "home"
        self.encrypt_worker: Optional[EncryptionWorker] = None
        self.decrypt_worker: Optional[DecryptionWorker] = None

        self.setWindowTitle(f"{APP_NAME} v{APP_VERSION}")
        self.resize(1380, 860)
        self.setMinimumSize(1180, 740)
        self.setStyleSheet(DARK_STYLE)
        self._build_shell()
        self._start_taskbar_timer()
        self.navigate("home")

    # ---------------------------- Shell ----------------------------
    def _build_shell(self) -> None:
        root = QWidget()
        root_layout = QHBoxLayout(root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)
        self.setCentralWidget(root)

        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(265)
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(18, 24, 18, 18)
        sidebar_layout.setSpacing(8)

        brand = QLabel("SAFE SIM LAB")
        brand.setObjectName("BrandTitle")
        sidebar_layout.addWidget(brand)
        subtitle = QLabel(f"{self.user['username']}  •  {self.user['role']}")
        subtitle.setObjectName("BrandSubTitle")
        subtitle.setWordWrap(True)
        sidebar_layout.addWidget(subtitle)

        divider = QFrame()
        divider.setFrameShape(QFrame.HLine)
        divider.setStyleSheet("color: #1F2937; background: #1F2937; max-height: 1px;")
        sidebar_layout.addWidget(divider)

        for page, label in self.NAV_ITEMS:
            btn = QPushButton(label)
            btn.setObjectName("NavButton")
            btn.setProperty("active", False)
            btn.clicked.connect(lambda _checked=False, p=page: self.navigate(p))
            allowed = authentication.has_permission(self.user["role"], self._permission_for_page(page))
            btn.setEnabled(allowed)
            btn.setToolTip("Access denied for current role" if not allowed else "")
            sidebar_layout.addWidget(btn)
            self.nav_buttons[page] = btn

        sidebar_layout.addStretch(1)
        logout = QPushButton("🚪  Logout")
        logout.clicked.connect(self.close)
        sidebar_layout.addWidget(logout)
        root_layout.addWidget(sidebar)

        main_area = QWidget()
        main_layout = QVBoxLayout(main_area)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.content = QWidget()
        self.content_layout = QVBoxLayout(self.content)
        self.content_layout.setContentsMargins(24, 22, 24, 22)
        self.content_layout.setSpacing(14)
        self.scroll.setWidget(self.content)
        main_layout.addWidget(self.scroll, 1)
        main_layout.addWidget(self._build_mini_taskbar())
        root_layout.addWidget(main_area, 1)

        self.statusBar().showMessage(self._status_text())

    def _build_mini_taskbar(self) -> QFrame:
        """Create a small OS-style taskbar with live app/system telemetry."""
        bar = QFrame()
        bar.setObjectName("MiniTaskBar")
        bar.setFixedHeight(54)
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(14, 8, 14, 8)
        layout.setSpacing(10)

        self.task_status_label = QLabel("🟢 Ready")
        self.task_status_label.setObjectName("TaskPillHealthy")
        self.cpu_label = QLabel("CPU --%")
        self.cpu_label.setObjectName("TaskPill")
        self.ram_label = QLabel("RAM --%")
        self.ram_label.setObjectName("TaskPill")
        self.app_mem_label = QLabel("App --")
        self.app_mem_label.setObjectName("TaskPill")
        self.proc_label = QLabel("Processes --")
        self.proc_label.setObjectName("TaskPill")
        self.clock_label = QLabel("--:--:--")
        self.clock_label.setObjectName("TaskPill")

        for widget in (
            self.task_status_label,
            self.cpu_label,
            self.ram_label,
            self.app_mem_label,
            self.proc_label,
        ):
            layout.addWidget(widget)
        layout.addStretch(1)
        open_cp = QPushButton("Control Panel")
        open_cp.clicked.connect(lambda: self.navigate("control_panel"))
        open_cp.setEnabled(authentication.has_permission(self.user["role"], "control_panel"))
        layout.addWidget(open_cp)
        layout.addWidget(self.clock_label)
        return bar

    def _start_taskbar_timer(self) -> None:
        self.taskbar_timer = QTimer(self)
        self.taskbar_timer.timeout.connect(self._update_taskbar)
        self.taskbar_timer.start(1000)
        self._update_taskbar()

    def _update_taskbar(self) -> None:
        snapshot = self.control_panel.snapshot()
        active_count = len([state for state in self.active_tasks.values() if state == "running"])
        if active_count:
            self.task_status_label.setText(f"🟡 {active_count} task running")
            self.task_status_label.setObjectName("TaskPillWarn")
        else:
            self.task_status_label.setText("🟢 Ready")
            self.task_status_label.setObjectName("TaskPillHealthy")
        self.task_status_label.style().unpolish(self.task_status_label)
        self.task_status_label.style().polish(self.task_status_label)

        self.cpu_label.setText(f"CPU {snapshot.get('cpu_percent', 0):.0f}%")
        self.ram_label.setText(f"RAM {snapshot.get('memory_percent', 0):.0f}%")
        self.app_mem_label.setText(f"App {snapshot.get('app_memory_rss_h', '--')}")
        self.proc_label.setText(f"Processes {snapshot.get('process_count', 0)}")
        self.clock_label.setText(snapshot.get("timestamp", "")[-8:])

    def _register_task(self, task_name: str, state: str, details: str = "") -> None:
        self.active_tasks[task_name] = state
        self.control_panel.log_task_event(task_name, state, self.user["username"], details)
        self._update_taskbar()

    def _permission_for_page(self, page: str) -> str:
        return {
            "home": "home",
            "encrypt": "encrypt",
            "decrypt": "decrypt",
            "users": "users",
            "vault": "vault",
            "reports": "reports",
            "logs": "logs",
            "control_panel": "control_panel",
            "settings": "settings",
        }.get(page, page)

    def _status_text(self) -> str:
        try:
            supported = get_total_supported_files(self.current_sandbox)
            encrypted = get_total_encrypted_files(self.current_sandbox)
            return f"Sandbox: {self.current_sandbox}    |    Plain supported files: {supported}    |    Encrypted files: {encrypted}"
        except Exception as exc:
            return f"Sandbox status unavailable: {exc}"

    def _refresh_status(self) -> None:
        self.statusBar().showMessage(self._status_text())

    def _clear_content(self) -> None:
        while self.content_layout.count():
            item = self.content_layout.takeAt(0)
            widget = item.widget()
            layout = item.layout()
            if widget:
                widget.deleteLater()
            elif layout:
                while layout.count():
                    child = layout.takeAt(0)
                    if child.widget():
                        child.widget().deleteLater()

    def navigate(self, page: str) -> None:
        permission = self._permission_for_page(page)
        if not authentication.has_permission(self.user["role"], permission):
            QMessageBox.warning(self, "Access denied", f"Your role cannot access: {page}")
            return
        self.active_page = page
        for name, btn in self.nav_buttons.items():
            btn.setProperty("active", name == page)
            btn.style().unpolish(btn)
            btn.style().polish(btn)
        self._clear_content()
        self._refresh_status()
        getattr(self, f"_page_{page}")()

    # --------------------------- Widgets ---------------------------
    def _header(self, title: str, subtitle: str = "") -> None:
        title_label = QLabel(title)
        title_label.setObjectName("PageTitle")
        self.content_layout.addWidget(title_label)
        if subtitle:
            subtitle_label = QLabel(subtitle)
            subtitle_label.setObjectName("PageSubtitle")
            subtitle_label.setWordWrap(True)
            self.content_layout.addWidget(subtitle_label)
        warning = QLabel(EDUCATIONAL_WARNING)
        warning.setObjectName("WarningBanner")
        warning.setWordWrap(True)
        self.content_layout.addWidget(warning)

    def _card(self, title: str, value: str, accent: str = "#38BDF8") -> QFrame:
        card = QFrame()
        card.setObjectName("Card")
        card.setMinimumHeight(118)
        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 16, 18, 16)
        line = QFrame()
        line.setObjectName("AccentLine")
        line.setFixedHeight(4)
        line.setStyleSheet(f"background: {accent}; border-radius: 2px;")
        layout.addWidget(line)
        title_label = QLabel(title)
        title_label.setObjectName("CardTitle")
        value_label = QLabel(value)
        value_label.setObjectName("CardValue")
        layout.addWidget(title_label)
        layout.addWidget(value_label)
        layout.addStretch(1)
        return card

    def _table(self, columns: List[str], rows: List[Dict], stretch_last: bool = True) -> QTableWidget:
        table = QTableWidget(len(rows), len(columns))
        table.setHorizontalHeaderLabels(columns)
        table.setAlternatingRowColors(True)
        table.setSelectionBehavior(QAbstractItemView.SelectRows)
        table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        table.verticalHeader().setVisible(False)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        if stretch_last and columns:
            table.horizontalHeader().setSectionResizeMode(len(columns) - 1, QHeaderView.Stretch)
        for row_idx, row in enumerate(rows):
            for col_idx, col in enumerate(columns):
                item = QTableWidgetItem(str(row.get(col, "")))
                table.setItem(row_idx, col_idx, item)
        return table

    def _selected_row_values(self, table: QTableWidget) -> Optional[List[str]]:
        selected = table.selectionModel().selectedRows()
        if not selected:
            return None
        row = selected[0].row()
        return [table.item(row, col).text() if table.item(row, col) else "" for col in range(table.columnCount())]

    def _append_log(self, widget: QTextEdit, message: str) -> None:
        widget.append(message)
        widget.ensureCursorVisible()

    def _embed_chart(self, parent_layout: QVBoxLayout, fig) -> None:
        apply_dark_matplotlib(fig)
        if FigureCanvas is None:
            parent_layout.addWidget(QLabel("Matplotlib Qt backend is not available."))
            return
        canvas = FigureCanvas(fig)
        canvas.setMinimumHeight(280)
        canvas.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        parent_layout.addWidget(canvas)

    # ---------------------------- Pages ----------------------------
    def _page_home(self) -> None:
        self._header("Dashboard", "Live training telemetry, workflow visualization, statistics, and recent activity.")
        summary = app_statistics.dashboard_summary()

        grid = QGridLayout()
        grid.setSpacing(12)
        cards = [
            ("Scanned Files", str(summary["scanned"]), "#38BDF8"),
            ("Encrypted Files", str(summary["encrypted"]), "#FB7185"),
            ("Decrypted Files", str(summary["decrypted"]), "#22C55E"),
            ("Avg Success", f"{summary['avg_success']:.1f}%", "#A78BFA"),
            ("Active Vault Keys", str(summary["active_keys"]), "#F59E0B"),
        ]
        for idx, (title, value, accent) in enumerate(cards):
            grid.addWidget(self._card(title, value, accent), 0, idx)
            grid.setColumnStretch(idx, 1)
        self.content_layout.addLayout(grid)

        splitter = QSplitter(Qt.Horizontal)
        charts_box = QGroupBox("Dark Analytics Charts")
        charts_layout = QVBoxLayout(charts_box)
        self._embed_chart(charts_layout, app_statistics.build_history_chart())
        self._embed_chart(charts_layout, app_statistics.build_file_type_chart())
        splitter.addWidget(charts_box)

        right = QWidget()
        right_layout = QVBoxLayout(right)
        workflow = QGroupBox("Educational Attack / Recovery Workflow")
        workflow_layout = QVBoxLayout(workflow)
        for index, stage in enumerate(WORKFLOW_STAGES, start=1):
            label = QLabel(f"{index:02d}.  {stage}")
            label.setStyleSheet("color: #D1FAE5; font-weight: 800; padding: 4px;")
            workflow_layout.addWidget(label)
            if index != len(WORKFLOW_STAGES):
                arrow = QLabel("      ↓")
                arrow.setStyleSheet("color: #64748B;")
                workflow_layout.addWidget(arrow)
        right_layout.addWidget(workflow)

        activity = QGroupBox("Recent Activity")
        activity_layout = QVBoxLayout(activity)
        activity_layout.addWidget(self._logs_table(12))
        right_layout.addWidget(activity, 1)
        splitter.addWidget(right)
        splitter.setSizes([760, 480])
        self.content_layout.addWidget(splitter, 1)
        self.content_layout.addStretch(1)

    def _page_encrypt(self) -> None:
        self._header("Encrypt Files — Safe Simulation", "Run a confined Fernet encryption exercise on supported files inside the sandbox only.")
        top = QHBoxLayout()
        select_btn = QPushButton("Select Sandbox Folder")
        select_btn.clicked.connect(self._select_sandbox)
        top.addWidget(select_btn)
        top.addWidget(QLabel(self._status_text()), 1)
        self.content_layout.addLayout(top)

        filter_box = QGroupBox("File Type Filtering")
        filter_layout = QVBoxLayout(filter_box)
        mode_row = QHBoxLayout()
        self.mode_all = QRadioButton("Encrypt all supported files")
        self.mode_include = QRadioButton("Encrypt selected extensions")
        self.mode_exclude = QRadioButton("Exclude selected extensions")
        self.mode_all.setChecked(True)
        self.filter_group = QButtonGroup(self)
        for btn in (self.mode_all, self.mode_include, self.mode_exclude):
            self.filter_group.addButton(btn)
            mode_row.addWidget(btn)
        mode_row.addStretch(1)
        filter_layout.addLayout(mode_row)

        ext_grid = QGridLayout()
        self.ext_checks: Dict[str, QCheckBox] = {}
        for i, ext in enumerate(sorted(SUPPORTED_EXTENSIONS.keys())):
            cb = QCheckBox(ext)
            cb.setChecked(True)
            self.ext_checks[ext] = cb
            ext_grid.addWidget(cb, i // 8, i % 8)
        filter_layout.addLayout(ext_grid)
        self.content_layout.addWidget(filter_box)

        controls = QHBoxLayout()
        self.encrypt_button = QPushButton("Start Safe Encryption Simulation")
        self.encrypt_button.setObjectName("PrimaryButton")
        self.encrypt_button.clicked.connect(self._start_encryption)
        self.encrypt_stage = QLabel("Waiting")
        self.encrypt_stage.setStyleSheet("color: #7DD3FC; font-weight: 900;")
        controls.addWidget(self.encrypt_button)
        controls.addWidget(self.encrypt_stage)
        controls.addStretch(1)
        self.content_layout.addLayout(controls)

        self.encrypt_progress = QProgressBar()
        self.encrypt_progress.setRange(0, 100)
        self.content_layout.addWidget(self.encrypt_progress)

        splitter = QSplitter(Qt.Horizontal)
        live_box = QGroupBox("Live Simulation Logs")
        live_layout = QVBoxLayout(live_box)
        self.encrypt_log = QTextEdit()
        self.encrypt_log.setReadOnly(True)
        live_layout.addWidget(self.encrypt_log)
        splitter.addWidget(live_box)

        key_box = QGroupBox("Generated Recovery Key")
        key_layout = QVBoxLayout(key_box)
        info = QLabel("Copy this Fernet key for recovery. It is also stored encrypted in the local training vault.")
        info.setWordWrap(True)
        key_layout.addWidget(info)
        self.key_output = QTextEdit()
        self.key_output.setReadOnly(True)
        key_layout.addWidget(self.key_output)
        splitter.addWidget(key_box)
        splitter.setSizes([820, 440])
        self.content_layout.addWidget(splitter, 1)

    def _page_decrypt(self) -> None:
        self._header("Decrypt / Authorized Recovery", "Validate user credentials and a Fernet key before restoring simulator-encrypted files.")
        form = QGroupBox("Recovery Credentials")
        layout = QGridLayout(form)
        layout.addWidget(QLabel("Key Identifier"), 0, 0)
        self.decrypt_key_id = QComboBox()
        self.decrypt_key_id.setEditable(True)
        self.decrypt_key_id.addItems([row["key_identifier"] for row in self.vault.list_keys()])
        layout.addWidget(self.decrypt_key_id, 0, 1)
        recover_btn = QPushButton("Recover Key from Vault")
        recover_btn.clicked.connect(self._recover_key_to_decrypt_box)
        layout.addWidget(recover_btn, 0, 2)

        layout.addWidget(QLabel("Your Password"), 1, 0)
        self.decrypt_password = QLineEdit()
        self.decrypt_password.setEchoMode(QLineEdit.Password)
        layout.addWidget(self.decrypt_password, 1, 1)
        layout.addWidget(QLabel("Fernet Key"), 2, 0, Qt.AlignTop)
        self.decrypt_key_text = QTextEdit()
        self.decrypt_key_text.setMinimumHeight(105)
        layout.addWidget(self.decrypt_key_text, 2, 1, 1, 2)
        self.content_layout.addWidget(form)

        controls = QHBoxLayout()
        self.decrypt_button = QPushButton("Start Authorized Recovery")
        self.decrypt_button.setObjectName("PrimaryButton")
        self.decrypt_button.clicked.connect(self._start_decryption)
        self.decrypt_stage = QLabel("Waiting")
        self.decrypt_stage.setStyleSheet("color: #7DD3FC; font-weight: 900;")
        controls.addWidget(self.decrypt_button)
        controls.addWidget(self.decrypt_stage)
        controls.addStretch(1)
        self.content_layout.addLayout(controls)

        self.decrypt_progress = QProgressBar()
        self.decrypt_progress.setRange(0, 100)
        self.content_layout.addWidget(self.decrypt_progress)

        logs = QGroupBox("Recovery Logs")
        logs_layout = QVBoxLayout(logs)
        self.decrypt_log = QTextEdit()
        self.decrypt_log.setReadOnly(True)
        logs_layout.addWidget(self.decrypt_log)
        self.content_layout.addWidget(logs, 1)

    def _page_users(self) -> None:
        self._header("User Management", "Administrator-only account creation, password reset, and role assignment.")
        self.user_manager = UserManager(self.user)
        body = QSplitter(Qt.Horizontal)
        table_box = QGroupBox("Users")
        table_layout = QVBoxLayout(table_box)
        self.users_table = QTableWidget()
        table_layout.addWidget(self.users_table)
        body.addWidget(table_box)

        form = QGroupBox("Add / Update User")
        form.setMaximumWidth(360)
        form_layout = QVBoxLayout(form)
        self.new_username = QLineEdit()
        self.new_password = QLineEdit()
        self.new_password.setEchoMode(QLineEdit.Password)
        self.new_role = QComboBox()
        self.new_role.addItems(ROLES)
        self.new_role.setCurrentText(ROLES[-1])
        form_layout.addWidget(QLabel("Username"))
        form_layout.addWidget(self.new_username)
        form_layout.addWidget(QLabel("Password"))
        form_layout.addWidget(self.new_password)
        form_layout.addWidget(QLabel("Role"))
        form_layout.addWidget(self.new_role)
        create_btn = QPushButton("Create User")
        create_btn.setObjectName("PrimaryButton")
        create_btn.clicked.connect(self._create_user)
        change_btn = QPushButton("Change Selected Password")
        change_btn.clicked.connect(self._change_selected_password)
        delete_btn = QPushButton("Delete Selected User")
        delete_btn.setObjectName("DangerButton")
        delete_btn.clicked.connect(self._delete_selected_user)
        for btn in (create_btn, change_btn, delete_btn):
            form_layout.addWidget(btn)
        form_layout.addStretch(1)
        body.addWidget(form)
        body.setSizes([900, 330])
        self.content_layout.addWidget(body, 1)
        self._refresh_users()

    def _page_vault(self) -> None:
        self._header("Secure Key Vault", "Encrypted local vault records support authorized classroom recovery and backup.")
        body = QSplitter(Qt.Horizontal)
        table_box = QGroupBox("Vault Records")
        table_layout = QVBoxLayout(table_box)
        self.vault_table = QTableWidget()
        table_layout.addWidget(self.vault_table)
        body.addWidget(table_box)

        actions = QGroupBox("Authorized Actions")
        actions.setMaximumWidth(390)
        actions_layout = QVBoxLayout(actions)
        refresh_btn = QPushButton("Refresh")
        refresh_btn.clicked.connect(self._refresh_vault)
        backup_btn = QPushButton("Backup Selected Key")
        backup_btn.clicked.connect(self._backup_selected_key)
        recover_btn = QPushButton("Recover Selected Key")
        recover_btn.setObjectName("PrimaryButton")
        recover_btn.clicked.connect(self._recover_selected_key_display)
        actions_layout.addWidget(refresh_btn)
        actions_layout.addWidget(backup_btn)
        actions_layout.addWidget(recover_btn)
        note = QLabel("Recovered keys are displayed only after administrator password verification.")
        note.setWordWrap(True)
        actions_layout.addWidget(note)
        self.vault_key_display = QTextEdit()
        self.vault_key_display.setReadOnly(True)
        actions_layout.addWidget(self.vault_key_display, 1)
        body.addWidget(actions)
        body.setSizes([900, 360])
        self.content_layout.addWidget(body, 1)
        self._refresh_vault()

    def _page_reports(self) -> None:
        self._header("Reports", "Generate CSV, Excel, PDF, and log exports for the training exercise.")
        actions = QHBoxLayout()
        gen_btn = QPushButton("Generate All Reports")
        gen_btn.setObjectName("PrimaryButton")
        gen_btn.clicked.connect(self._generate_reports)
        export_btn = QPushButton("Export Logs")
        export_btn.clicked.connect(self._export_logs)
        actions.addWidget(gen_btn)
        actions.addWidget(export_btn)
        actions.addStretch(1)
        self.content_layout.addLayout(actions)

        self.report_output = QTextEdit()
        self.report_output.setReadOnly(True)
        self.report_output.setMaximumHeight(150)
        self.content_layout.addWidget(self.report_output)

        box = QGroupBox("Statistics History")
        box_layout = QVBoxLayout(box)
        rows = app_statistics.statistics_table(100)
        columns = ["id", "timestamp", "scanned_files", "encrypted_files", "decrypted_files", "success_rate", "username"]
        box_layout.addWidget(self._table(columns, rows))
        self.content_layout.addWidget(box, 1)

    def _page_logs(self) -> None:
        self._header("Activity Logs", "Auditable events for logins, simulations, key operations, failures, and errors.")
        row = QHBoxLayout()
        refresh_btn = QPushButton("Refresh")
        refresh_btn.clicked.connect(lambda: self.navigate("logs"))
        row.addWidget(refresh_btn)
        row.addStretch(1)
        self.content_layout.addLayout(row)
        box = QGroupBox("Activity Trail")
        box_layout = QVBoxLayout(box)
        box_layout.addWidget(self._logs_table(500))
        self.content_layout.addWidget(box, 1)

    def _page_control_panel(self) -> None:
        self._header(
            "Control Panel & Mini Task Manager",
            "Read-only OS telemetry, application task events, memory visibility, and project health for safe training operations.",
        )
        snapshot = self.control_panel.snapshot()
        health = self.control_panel.project_health()

        grid = QGridLayout()
        grid.setSpacing(12)
        cards = [
            ("CPU Load", f"{snapshot.get('cpu_percent', 0):.0f}%", "#38BDF8"),
            ("RAM Used", f"{snapshot.get('memory_percent', 0):.0f}%", "#A78BFA"),
            ("App Memory", str(snapshot.get("app_memory_rss_h", "--")), "#22C55E"),
            ("Processes", str(snapshot.get("process_count", 0)), "#F59E0B"),
            ("Disk Used", f"{snapshot.get('disk_percent', 0):.0f}%", "#FB7185"),
        ]
        for idx, (title, value, accent) in enumerate(cards):
            grid.addWidget(self._card(title, value, accent), 0, idx)
            grid.setColumnStretch(idx, 1)
        self.content_layout.addLayout(grid)

        actions = QHBoxLayout()
        refresh_btn = QPushButton("Refresh Control Panel")
        refresh_btn.clicked.connect(lambda: self.navigate("control_panel"))
        optimize_btn = QPushButton("Optimize App Memory Only")
        optimize_btn.setObjectName("PrimaryButton")
        optimize_btn.clicked.connect(self._optimize_app_memory)
        actions.addWidget(refresh_btn)
        actions.addWidget(optimize_btn)
        actions.addStretch(1)
        self.content_layout.addLayout(actions)

        safety_note = QLabel(
            "Control Panel safety: process and memory data are read-only. The app does not kill processes, alter OS memory settings, "
            "change services, edit startup entries, or modify system files. 'Optimize App Memory' only runs Python garbage collection "
            "inside this application process."
        )
        safety_note.setObjectName("WarningBanner")
        safety_note.setWordWrap(True)
        self.content_layout.addWidget(safety_note)

        splitter = QSplitter(Qt.Vertical)

        top_split = QSplitter(Qt.Horizontal)
        health_box = QGroupBox("Project Health")
        health_layout = QVBoxLayout(health_box)
        health_rows = [{"metric": key, "value": value} for key, value in health.items()]
        health_layout.addWidget(self._table(["metric", "value"], health_rows))
        top_split.addWidget(health_box)

        rec_box = QGroupBox("Memory & Operations Recommendations")
        rec_layout = QVBoxLayout(rec_box)
        for recommendation in self.control_panel.memory_recommendations():
            label = QLabel(f"• {recommendation}")
            label.setWordWrap(True)
            label.setStyleSheet("color: #D1FAE5; font-weight: 700; padding: 4px;")
            rec_layout.addWidget(label)
        rec_layout.addStretch(1)
        top_split.addWidget(rec_box)
        top_split.setSizes([640, 560])
        splitter.addWidget(top_split)

        process_box = QGroupBox("Read-only OS Process Monitor")
        process_layout = QVBoxLayout(process_box)
        process_columns = ["pid", "name", "username", "cpu_percent", "memory_percent", "status", "started"]
        process_layout.addWidget(self._table(process_columns, self.control_panel.top_processes(40)))
        splitter.addWidget(process_box)

        task_box = QGroupBox("Application Task Event Log")
        task_layout = QVBoxLayout(task_box)
        task_columns = ["timestamp", "username", "task_name", "details"]
        task_layout.addWidget(self._table(task_columns, self.control_panel.recent_task_events(80)))
        splitter.addWidget(task_box)
        splitter.setSizes([260, 390, 240])
        self.content_layout.addWidget(splitter, 1)

    def _page_settings(self) -> None:
        self._header("Settings", "Sandbox selection and simulation safety guarantees.")
        sandbox_box = QGroupBox("Sandbox Folder")
        sandbox_layout = QVBoxLayout(sandbox_box)
        sandbox_layout.addWidget(QLabel("All file processing is restricted to this folder:"))
        path_label = QLabel(str(self.current_sandbox))
        path_label.setWordWrap(True)
        path_label.setStyleSheet("color: #7DD3FC; font-weight: 800;")
        sandbox_layout.addWidget(path_label)
        select_btn = QPushButton("Select Sandbox Folder")
        select_btn.clicked.connect(self._select_sandbox)
        sandbox_layout.addWidget(select_btn, alignment=Qt.AlignLeft)
        self.content_layout.addWidget(sandbox_box)

        safety = QGroupBox("Safety Guarantees")
        safety_layout = QVBoxLayout(safety)
        safety_text = QLabel(
            "• Operates only inside the selected sandbox folder.\n"
            "• Skips symlinks and validates resolved paths to prevent directory traversal.\n"
            "• Does not modify OS settings, registry, startup entries, services, or system files.\n"
            "• Does not self-replicate, persist, spread over networks, or include payment features.\n"
            "• Uses Fernet cryptography only for controlled classroom demonstration and authorized recovery."
        )
        safety_text.setWordWrap(True)
        safety_text.setStyleSheet("line-height: 150%; color: #D1D5DB;")
        safety_layout.addWidget(safety_text)
        self.content_layout.addWidget(safety)
        self.content_layout.addStretch(1)

    # --------------------------- Actions ---------------------------
    def _optimize_app_memory(self) -> None:
        result = self.control_panel.optimize_application_memory(self.user["username"])
        QMessageBox.information(
            self,
            "Application memory optimized",
            "Python garbage collection completed for this application process only.\n\n"
            f"Collected objects: {result['collected_objects']}\n"
            f"Before: {result['before_app_memory']}\n"
            f"After: {result['after_app_memory']}",
        )
        self._update_taskbar()
        if self.active_page == "control_panel":
            self.navigate("control_panel")

    def _select_sandbox(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Select sandbox folder", str(self.current_sandbox))
        if not folder:
            return
        try:
            self.current_sandbox = save_sandbox_path(folder)
            database.log_action("SANDBOX_SELECTED", filename=str(self.current_sandbox), username=self.user["username"])
            self._refresh_status()
            QMessageBox.information(self, "Sandbox selected", f"Sandbox set to:\n{self.current_sandbox}")
            self.navigate(self.active_page)
        except Exception as exc:
            QMessageBox.critical(self, "Invalid sandbox", str(exc))

    def _filter_mode(self) -> str:
        if self.mode_include.isChecked():
            return "include"
        if self.mode_exclude.isChecked():
            return "exclude"
        return "all"

    def _start_encryption(self) -> None:
        if not authentication.has_permission(self.user["role"], "encrypt"):
            QMessageBox.warning(self, "Access denied", "Your role cannot run encryption simulations.")
            return
        reply = QMessageBox.question(
            self,
            "Confirm safe simulation",
            "This will encrypt supported files inside the selected sandbox only and rename them with .safeenc. Continue?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return
        selected = [ext for ext, cb in self.ext_checks.items() if cb.isChecked()]
        self.encrypt_button.setEnabled(False)
        self.encrypt_progress.setValue(0)
        self.key_output.clear()
        self.encrypt_log.clear()

        self.encrypt_worker = EncryptionWorker(self.current_sandbox, self.user["username"], self._filter_mode(), selected)
        self.encrypt_worker.progress.connect(self.encrypt_progress.setValue)
        self.encrypt_worker.stage.connect(lambda name, pct: (self.encrypt_stage.setText(f"{name} ({pct}%)"), self.encrypt_progress.setValue(pct)))
        self.encrypt_worker.log.connect(lambda msg: self._append_log(self.encrypt_log, msg))
        self.encrypt_worker.completed.connect(self._encryption_completed)
        self.encrypt_worker.failed.connect(self._operation_failed)
        self.encrypt_worker.finished.connect(lambda: self.encrypt_button.setEnabled(True))
        self._register_task("Encryption Simulation", "running", f"sandbox={self.current_sandbox}")
        self.encrypt_worker.start()

    def _encryption_completed(self, result: Dict) -> None:
        self.key_output.setPlainText(f"Key Identifier:\n{result['key_identifier']}\n\nFernet Key:\n{result['fernet_key']}\n")
        self.encrypt_stage.setText("Complete")
        self.encrypt_progress.setValue(100)
        self._register_task("Encryption Simulation", "completed", f"encrypted={result.get('encrypted_files', 0)}; run_id={result.get('run_id', '')}")
        self._refresh_status()
        QMessageBox.information(
            self,
            "Simulation complete",
            f"Encrypted {result['encrypted_files']} of {result['scanned_files']} files in {format_duration(result['duration'])}.\n"
            "Copy the Fernet key or recover it later from the vault.",
        )

    def _recover_key_to_decrypt_box(self) -> None:
        key_id = self.decrypt_key_id.currentText().strip()
        if not key_id:
            QMessageBox.warning(self, "Select key", "Select or enter a key identifier first.")
            return
        password, ok = QInputDialog.getText(self, "Vault authorization", "Enter your administrator password:", QLineEdit.Password)
        if not ok:
            return
        try:
            key = self.vault.recover_key_authorized(key_id, self.user["username"], password)
            self.decrypt_key_text.setPlainText(key.decode("ascii"))
            QMessageBox.information(self, "Key recovered", "Key recovered from encrypted vault record.")
        except VaultError as exc:
            QMessageBox.critical(self, "Vault error", str(exc))

    def _start_decryption(self) -> None:
        key_text = self.decrypt_key_text.toPlainText().strip()
        password = self.decrypt_password.text()
        key_id = self.decrypt_key_id.currentText().strip() or None
        if not key_text:
            QMessageBox.warning(self, "Missing key", "Paste a Fernet key or recover one from the vault first.")
            return
        self.decrypt_button.setEnabled(False)
        self.decrypt_progress.setValue(0)
        self.decrypt_log.clear()

        self.decrypt_worker = DecryptionWorker(self.current_sandbox, self.user["username"], key_text, password, key_id)
        self.decrypt_worker.progress.connect(self.decrypt_progress.setValue)
        self.decrypt_worker.stage.connect(lambda name, pct: (self.decrypt_stage.setText(f"{name} ({pct}%)"), self.decrypt_progress.setValue(pct)))
        self.decrypt_worker.log.connect(lambda msg: self._append_log(self.decrypt_log, msg))
        self.decrypt_worker.completed.connect(self._decryption_completed)
        self.decrypt_worker.failed.connect(self._operation_failed)
        self.decrypt_worker.finished.connect(lambda: self.decrypt_button.setEnabled(True))
        self._register_task("Recovery / Decryption", "running", f"sandbox={self.current_sandbox}; key_id={key_id or 'manual'}")
        self.decrypt_worker.start()

    def _decryption_completed(self, result: Dict) -> None:
        self.decrypt_stage.setText("Complete")
        self.decrypt_progress.setValue(100)
        self._register_task("Recovery / Decryption", "completed", f"decrypted={result.get('decrypted_files', 0)}; run_id={result.get('run_id', '')}")
        self._refresh_status()
        QMessageBox.information(
            self,
            "Recovery complete",
            f"Restored {result['decrypted_files']} files in {format_duration(result['duration'])}.",
        )

    def _operation_failed(self, title: str, message: str) -> None:
        for task_name, state in list(self.active_tasks.items()):
            if state == "running":
                self._register_task(task_name, "failed", message)
        self._refresh_status()
        QMessageBox.critical(self, title, message)

    def _logs_table(self, limit: int) -> QTableWidget:
        columns = ["timestamp", "username", "action", "filename", "details"]
        return self._table(columns, database.get_recent_logs(limit))

    def _refresh_users(self) -> None:
        rows = self.user_manager.list_users()
        columns = ["id", "username", "role", "created_at"]
        new_table = self._table(columns, rows)
        parent_layout = self.users_table.parentWidget().layout()
        parent_layout.replaceWidget(self.users_table, new_table)
        self.users_table.deleteLater()
        self.users_table = new_table

    def _create_user(self) -> None:
        try:
            self.user_manager.add_user(self.new_username.text(), self.new_password.text(), self.new_role.currentText())
            self.new_username.clear()
            self.new_password.clear()
            self._refresh_users()
            QMessageBox.information(self, "User created", "User account created.")
        except Exception as exc:
            QMessageBox.critical(self, "User error", str(exc))

    def _delete_selected_user(self) -> None:
        values = self._selected_row_values(self.users_table)
        if not values:
            QMessageBox.warning(self, "No selection", "Select a user first.")
            return
        if QMessageBox.question(self, "Delete user", f"Delete user {values[1]}?") != QMessageBox.Yes:
            return
        try:
            self.user_manager.delete_user(int(values[0]))
            self._refresh_users()
        except Exception as exc:
            QMessageBox.critical(self, "User error", str(exc))

    def _change_selected_password(self) -> None:
        values = self._selected_row_values(self.users_table)
        if not values:
            QMessageBox.warning(self, "No selection", "Select a user first.")
            return
        password, ok = QInputDialog.getText(self, "Change password", f"New password for {values[1]}:", QLineEdit.Password)
        if not ok or not password:
            return
        try:
            self.user_manager.change_password(values[1], password)
            QMessageBox.information(self, "Password changed", "Password updated.")
        except Exception as exc:
            QMessageBox.critical(self, "User error", str(exc))

    def _refresh_vault(self) -> None:
        rows = self.vault.list_keys()
        columns = ["id", "key_identifier", "creation_time", "status", "username"]
        new_table = self._table(columns, rows)
        parent_layout = self.vault_table.parentWidget().layout()
        parent_layout.replaceWidget(self.vault_table, new_table)
        self.vault_table.deleteLater()
        self.vault_table = new_table

    def _selected_key_id(self) -> Optional[str]:
        values = self._selected_row_values(self.vault_table)
        if not values:
            QMessageBox.warning(self, "No selection", "Select a key record first.")
            return None
        return values[1]

    def _backup_selected_key(self) -> None:
        key_id = self._selected_key_id()
        if not key_id:
            return
        try:
            path = self.vault.backup_key(key_id, self.user["username"])
            QMessageBox.information(self, "Backup created", f"Backup saved to:\n{path}")
        except VaultError as exc:
            QMessageBox.critical(self, "Vault error", str(exc))

    def _recover_selected_key_display(self) -> None:
        key_id = self._selected_key_id()
        if not key_id:
            return
        password, ok = QInputDialog.getText(self, "Vault authorization", "Enter your administrator password:", QLineEdit.Password)
        if not ok:
            return
        try:
            key = self.vault.recover_key_authorized(key_id, self.user["username"], password)
            self.vault_key_display.setPlainText(key.decode("ascii"))
        except VaultError as exc:
            QMessageBox.critical(self, "Vault error", str(exc))

    def _generate_reports(self) -> None:
        try:
            paths = self.reporter.generate_all()
            self.report_output.append("Generated reports:\n" + "\n".join(f"{kind}: {path}" for kind, path in paths.items()) + "\n")
            QMessageBox.information(self, "Reports generated", "CSV, Excel, and PDF reports generated.")
        except Exception as exc:
            QMessageBox.critical(self, "Report error", str(exc))

    def _export_logs(self) -> None:
        try:
            path = self.reporter.export_logs()
            self.report_output.append(f"Exported logs: {path}")
            QMessageBox.information(self, "Logs exported", f"Logs exported to:\n{path}")
        except Exception as exc:
            QMessageBox.critical(self, "Export error", str(exc))

    def closeEvent(self, event) -> None:  # noqa: N802 - Qt naming convention
        try:
            authentication.logout(self.user["username"])
        finally:
            super().closeEvent(event)


def run_app(user: Dict) -> int:
    """Start the professional PySide6 UI for an authenticated user."""
    app = QApplication.instance() or QApplication([])
    app.setApplicationName(APP_NAME)
    app.setStyleSheet(DARK_STYLE)
    window = SafeRansomwareMainWindow(user)
    window.show()
    return app.exec()
