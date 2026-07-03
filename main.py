"""Entry point for the Advanced Safe Ransomware Simulation application.

The desktop UI is implemented with PySide6 and a professional dark theme.
No Tkinter, CustomTkinter, or Gradio UI code is used.
"""
from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication, QMessageBox

import authentication
import database
from config import APP_NAME
from gui import DARK_STYLE, LoginDialog, SafeRansomwareMainWindow
from utils import ensure_app_directories


def main() -> int:
    ensure_app_directories()
    database.init_db()
    authentication.ensure_default_admin()

    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setStyleSheet(DARK_STYLE)

    login = LoginDialog()
    if login.exec() != LoginDialog.Accepted or not login.user:
        return 0

    try:
        window = SafeRansomwareMainWindow(login.user)
        window.show()
        return app.exec()
    except Exception as exc:
        QMessageBox.critical(None, "Application error", str(exc))
        return 1


if __name__ == "__main__":
    sys.exit(main())
