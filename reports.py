"""CSV, Excel, PDF report generation."""
from __future__ import annotations

import shutil
from datetime import datetime
from pathlib import Path
from typing import Dict

import pandas as pd
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.figure import Figure

import database
from config import ACTIVITY_LOG_PATH, REPORTS_DIR
import statistics as app_statistics


class ReportError(Exception):
    pass


class ReportGenerator:
    def __init__(self, output_dir: Path = REPORTS_DIR):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def _stamp(self) -> str:
        return datetime.now().strftime("%Y%m%d_%H%M%S")

    def _load_frames(self) -> Dict[str, pd.DataFrame]:
        with database.get_connection() as conn:
            frames = {
                "encryption_history": pd.read_sql_query(
                    "SELECT * FROM file_records ORDER BY id DESC", conn
                ),
                "user_activity": pd.read_sql_query("SELECT * FROM logs ORDER BY id DESC", conn),
                "statistics": pd.read_sql_query("SELECT * FROM statistics ORDER BY id DESC", conn),
                "keys": pd.read_sql_query(
                    "SELECT id, key_identifier, creation_time, status, username FROM keys ORDER BY id DESC", conn
                ),
                "users": pd.read_sql_query("SELECT id, username, role, created_at FROM users ORDER BY username", conn),
            }
        return frames

    def generate_csv_report(self) -> Path:
        frames = self._load_frames()
        path = self.output_dir / f"safe_simulation_report_{self._stamp()}.csv"
        combined = []
        for name, df in frames.items():
            section = pd.DataFrame({"section": [name]})
            combined.append(section)
            combined.append(df)
            combined.append(pd.DataFrame([{}]))
        pd.concat(combined, ignore_index=True, sort=False).to_csv(path, index=False)
        database.log_action("CSV_REPORT_GENERATED", filename=str(path), username="system")
        return path

    def generate_excel_report(self) -> Path:
        frames = self._load_frames()
        path = self.output_dir / f"safe_simulation_report_{self._stamp()}.xlsx"
        with pd.ExcelWriter(path) as writer:
            for name, df in frames.items():
                df.to_excel(writer, sheet_name=name[:31], index=False)
        database.log_action("EXCEL_REPORT_GENERATED", filename=str(path), username="system")
        return path

    def generate_pdf_report(self) -> Path:
        summary = app_statistics.dashboard_summary()
        path = self.output_dir / f"safe_simulation_report_{self._stamp()}.pdf"
        with PdfPages(path) as pdf:
            fig = Figure(figsize=(8.27, 11.69), dpi=100)
            ax = fig.add_subplot(111)
            ax.axis("off")
            lines = [
                "Advanced Safe Ransomware Simulation and Recovery System",
                "Educational Cybersecurity Training Report",
                "",
                f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
                "",
                "Safety Notice: This report describes a sandbox-confined simulation only.",
                "",
                f"Total scanned files: {summary['scanned']}",
                f"Total encrypted files: {summary['encrypted']}",
                f"Total decrypted files: {summary['decrypted']}",
                f"Average success rate: {summary['avg_success']:.1f}%",
                f"Total encryption time: {summary['encryption_time']:.2f}s",
                f"Total decryption time: {summary['decryption_time']:.2f}s",
                f"Active keys in vault: {summary['active_keys']}",
                f"Registered users: {summary['users']}",
            ]
            ax.text(0.05, 0.95, "\n".join(lines), va="top", fontsize=12)
            pdf.savefig(fig)

            pdf.savefig(app_statistics.build_file_type_chart())
            pdf.savefig(app_statistics.build_history_chart())
        database.log_action("PDF_REPORT_GENERATED", filename=str(path), username="system")
        return path

    def generate_all(self) -> Dict[str, Path]:
        return {
            "csv": self.generate_csv_report(),
            "excel": self.generate_excel_report(),
            "pdf": self.generate_pdf_report(),
        }

    def export_logs(self) -> Path:
        path = self.output_dir / f"activity_log_export_{self._stamp()}.log"
        shutil.copy2(ACTIVITY_LOG_PATH, path)
        database.log_action("LOGS_EXPORTED", filename=str(path), username="system")
        return path
