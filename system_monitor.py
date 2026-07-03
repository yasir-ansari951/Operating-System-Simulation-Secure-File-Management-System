"""Read-only operating-system telemetry for the professional Control Panel.

This module does **not** change OS settings, kill processes, alter services,
modify startup entries, or write outside the project directory. It provides
read-only process, CPU, memory, disk, and application-runtime information for
training dashboards.
"""
from __future__ import annotations

import gc
import os
import platform
import sys
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path
from typing import Dict, List

import database
from config import BASE_DIR, DB_PATH, LOG_DIR, REPORTS_DIR, VAULT_DIR, DEFAULT_SANDBOX_DIR
from utils import readable_size

try:  # psutil is optional at import time but included in requirements.txt
    import psutil
except Exception:  # pragma: no cover - fallback for incomplete environments
    psutil = None


@dataclass
class SystemSnapshot:
    timestamp: str
    os_name: str
    python_version: str
    cpu_percent: float
    memory_total: int
    memory_used: int
    memory_available: int
    memory_percent: float
    disk_total: int
    disk_used: int
    disk_free: int
    disk_percent: float
    process_count: int
    app_pid: int
    app_memory_rss: int
    app_cpu_percent: float
    psutil_available: bool

    def as_dict(self) -> Dict:
        data = asdict(self)
        data.update(
            {
                "memory_total_h": readable_size(self.memory_total),
                "memory_used_h": readable_size(self.memory_used),
                "memory_available_h": readable_size(self.memory_available),
                "disk_total_h": readable_size(self.disk_total),
                "disk_used_h": readable_size(self.disk_used),
                "disk_free_h": readable_size(self.disk_free),
                "app_memory_rss_h": readable_size(self.app_memory_rss),
            }
        )
        return data


def _zero_snapshot() -> SystemSnapshot:
    return SystemSnapshot(
        timestamp=datetime.now().isoformat(timespec="seconds"),
        os_name=f"{platform.system()} {platform.release()}",
        python_version=sys.version.split()[0],
        cpu_percent=0.0,
        memory_total=0,
        memory_used=0,
        memory_available=0,
        memory_percent=0.0,
        disk_total=0,
        disk_used=0,
        disk_free=0,
        disk_percent=0.0,
        process_count=0,
        app_pid=os.getpid(),
        app_memory_rss=0,
        app_cpu_percent=0.0,
        psutil_available=False,
    )


def get_system_snapshot() -> Dict:
    """Return current read-only system telemetry as a dictionary."""
    if psutil is None:
        return _zero_snapshot().as_dict()

    vm = psutil.virtual_memory()
    disk = psutil.disk_usage(str(BASE_DIR))
    proc = psutil.Process(os.getpid())
    try:
        app_cpu = proc.cpu_percent(interval=None)
    except Exception:
        app_cpu = 0.0
    try:
        app_rss = proc.memory_info().rss
    except Exception:
        app_rss = 0

    snapshot = SystemSnapshot(
        timestamp=datetime.now().isoformat(timespec="seconds"),
        os_name=f"{platform.system()} {platform.release()}",
        python_version=sys.version.split()[0],
        cpu_percent=float(psutil.cpu_percent(interval=None)),
        memory_total=int(vm.total),
        memory_used=int(vm.used),
        memory_available=int(vm.available),
        memory_percent=float(vm.percent),
        disk_total=int(disk.total),
        disk_used=int(disk.used),
        disk_free=int(disk.free),
        disk_percent=float(disk.percent),
        process_count=len(psutil.pids()),
        app_pid=os.getpid(),
        app_memory_rss=int(app_rss),
        app_cpu_percent=float(app_cpu),
        psutil_available=True,
    )
    return snapshot.as_dict()


def get_top_processes(limit: int = 25) -> List[Dict]:
    """Return a read-only process table sorted by memory usage.

    The function reads process metadata only. It never terminates, suspends, or
    modifies processes.
    """
    if psutil is None:
        return []
    rows: List[Dict] = []
    attrs = ["pid", "name", "username", "cpu_percent", "memory_percent", "status", "create_time"]
    for proc in psutil.process_iter(attrs=attrs):
        try:
            info = proc.info
            rows.append(
                {
                    "pid": info.get("pid", ""),
                    "name": info.get("name", ""),
                    "username": info.get("username", ""),
                    "cpu_percent": round(float(info.get("cpu_percent") or 0.0), 2),
                    "memory_percent": round(float(info.get("memory_percent") or 0.0), 2),
                    "status": info.get("status", ""),
                    "started": datetime.fromtimestamp(info.get("create_time") or 0).strftime("%Y-%m-%d %H:%M:%S")
                    if info.get("create_time")
                    else "",
                }
            )
        except Exception:
            continue
    rows.sort(key=lambda r: float(r.get("memory_percent") or 0.0), reverse=True)
    return rows[:limit]


def get_project_health() -> Dict:
    """Return project-local storage and database health details."""
    def dir_size(path: Path) -> int:
        total = 0
        if not path.exists():
            return 0
        for item in path.rglob("*"):
            try:
                if item.is_file() and not item.is_symlink():
                    total += item.stat().st_size
            except OSError:
                continue
        return total

    db_size = DB_PATH.stat().st_size if DB_PATH.exists() else 0
    return {
        "database_path": str(DB_PATH),
        "database_size": readable_size(db_size),
        "logs_size": readable_size(dir_size(LOG_DIR)),
        "vault_size": readable_size(dir_size(VAULT_DIR)),
        "reports_size": readable_size(dir_size(REPORTS_DIR)),
        "sandbox_size": readable_size(dir_size(DEFAULT_SANDBOX_DIR)),
        "project_root": str(BASE_DIR),
    }


def optimize_application_memory(username: str = "system") -> Dict:
    """Run Python garbage collection for this application process only.

    This is intentionally *not* an OS memory cleaner. It does not modify other
    processes or system memory settings.
    """
    before = get_system_snapshot()
    collected = gc.collect()
    after = get_system_snapshot()
    database.log_action(
        "APP_MEMORY_GC",
        username=username,
        details=f"Garbage collector reclaimed {collected} Python objects; app RSS {before.get('app_memory_rss_h')} -> {after.get('app_memory_rss_h')}",
    )
    return {
        "collected_objects": collected,
        "before_app_memory": before.get("app_memory_rss_h"),
        "after_app_memory": after.get("app_memory_rss_h"),
    }
