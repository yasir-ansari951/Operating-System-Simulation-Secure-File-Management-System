"""Statistics aggregation and matplotlib chart builders."""
from __future__ import annotations

from typing import Dict, List

import pandas as pd
from matplotlib.figure import Figure

import database


def dashboard_summary() -> Dict:
    stats = database.fetch_one(
        """
        SELECT
            COALESCE(SUM(scanned_files), 0) AS scanned,
            COALESCE(SUM(encrypted_files), 0) AS encrypted,
            COALESCE(SUM(decrypted_files), 0) AS decrypted,
            COALESCE(AVG(NULLIF(success_rate, 0)), 0) AS avg_success,
            COALESCE(SUM(encryption_time), 0) AS encryption_time,
            COALESCE(SUM(decryption_time), 0) AS decryption_time
        FROM statistics
        """
    ) or {}
    active_keys = database.fetch_one("SELECT COUNT(*) AS count FROM keys WHERE status = 'active'") or {"count": 0}
    users = database.fetch_one("SELECT COUNT(*) AS count FROM users") or {"count": 0}
    return {
        "scanned": int(stats.get("scanned", 0) or 0),
        "encrypted": int(stats.get("encrypted", 0) or 0),
        "decrypted": int(stats.get("decrypted", 0) or 0),
        "avg_success": float(stats.get("avg_success", 0) or 0),
        "encryption_time": float(stats.get("encryption_time", 0) or 0),
        "decryption_time": float(stats.get("decryption_time", 0) or 0),
        "active_keys": int(active_keys.get("count", 0) or 0),
        "users": int(users.get("count", 0) or 0),
    }


def file_type_dataframe() -> pd.DataFrame:
    rows = database.summarize_file_types()
    if not rows:
        return pd.DataFrame(columns=["file_type", "count"])
    return pd.DataFrame(rows)


def history_dataframe(limit: int = 100) -> pd.DataFrame:
    rows = list(reversed(database.get_statistics_history(limit)))
    if not rows:
        return pd.DataFrame(columns=["timestamp", "encrypted_files", "decrypted_files", "success_rate"])
    return pd.DataFrame(rows)


def build_file_type_chart() -> Figure:
    fig = Figure(figsize=(4.5, 3), dpi=100)
    ax = fig.add_subplot(111)
    df = file_type_dataframe()
    if df.empty:
        ax.text(0.5, 0.5, "No file data yet", ha="center", va="center")
        ax.set_axis_off()
    else:
        ax.bar(df["file_type"], df["count"], color="#2A9D8F")
        ax.set_title("Most Processed File Types")
        ax.set_xlabel("Type")
        ax.set_ylabel("Files")
    fig.tight_layout()
    return fig


def build_history_chart() -> Figure:
    fig = Figure(figsize=(5.2, 3), dpi=100)
    ax = fig.add_subplot(111)
    df = history_dataframe(30)
    if df.empty:
        ax.text(0.5, 0.5, "No simulation history yet", ha="center", va="center")
        ax.set_axis_off()
    else:
        x = range(1, len(df) + 1)
        ax.plot(x, df["encrypted_files"], marker="o", label="Encrypted", color="#E76F51")
        ax.plot(x, df["decrypted_files"], marker="o", label="Decrypted", color="#264653")
        ax.set_title("Historical Processing Records")
        ax.set_xlabel("Run")
        ax.set_ylabel("Files")
        ax.legend(loc="best")
    fig.tight_layout()
    return fig


def statistics_table(limit: int = 50) -> List[Dict]:
    return database.get_statistics_history(limit)
