"""Control Panel service for application health, task events, and safe telemetry.

The Control Panel is deliberately read-only with respect to the host operating
system. It can show telemetry and run Python garbage collection for this app
process, but it does not modify OS settings, services, startup entries, files
outside the project, or other processes.
"""
from __future__ import annotations

from datetime import datetime
from typing import Dict, List

import database
import system_monitor


class ControlPanelService:
    """Facade used by the GUI Control Panel and mini taskbar."""

    def snapshot(self) -> Dict:
        return system_monitor.get_system_snapshot()

    def top_processes(self, limit: int = 25) -> List[Dict]:
        return system_monitor.get_top_processes(limit)

    def project_health(self) -> Dict:
        return system_monitor.get_project_health()

    def optimize_application_memory(self, username: str) -> Dict:
        return system_monitor.optimize_application_memory(username=username)

    def log_task_event(self, task_name: str, state: str, username: str, details: str = "") -> None:
        database.log_action(
            "TASK_EVENT",
            filename=task_name,
            username=username,
            details=f"state={state}; {details}".strip(),
        )

    def recent_task_events(self, limit: int = 50) -> List[Dict]:
        return database.fetch_all(
            """
            SELECT id, timestamp, username, filename AS task_name, details
            FROM logs
            WHERE action = 'TASK_EVENT'
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        )

    def memory_recommendations(self) -> List[str]:
        snap = self.snapshot()
        recommendations: List[str] = []
        if not snap.get("psutil_available"):
            return ["Install psutil from requirements.txt for live OS telemetry."]
        if float(snap.get("memory_percent") or 0) > 85:
            recommendations.append("Host memory usage is high. Close unrelated applications before large simulations.")
        if float(snap.get("disk_percent") or 0) > 85:
            recommendations.append("Project disk volume is nearly full. Export reports and archive old lab data.")
        if float(snap.get("app_memory_rss") or 0) > 512 * 1024 * 1024:
            recommendations.append("Application memory is elevated. Use 'Optimize App Memory' after long sessions.")
        if not recommendations:
            recommendations.append("System resources are within normal training-lab thresholds.")
        recommendations.append("Safety rule: this panel is read-only and never controls external OS processes.")
        return recommendations

    def control_panel_summary(self) -> Dict:
        return {
            "generated_at": datetime.now().isoformat(timespec="seconds"),
            "snapshot": self.snapshot(),
            "project_health": self.project_health(),
            "recommendations": self.memory_recommendations(),
        }
