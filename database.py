"""SQLite database layer for users, logs, statistics, keys, and file records."""
from __future__ import annotations

import json
import logging
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

from config import ACTIVITY_LOG_PATH, DB_PATH
from utils import ensure_app_directories, now_iso

logger = logging.getLogger("safe_ransomware_sim")


def setup_logging() -> None:
    ensure_app_directories()
    logger.setLevel(logging.INFO)
    if not logger.handlers:
        formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")
        file_handler = logging.FileHandler(ACTIVITY_LOG_PATH, encoding="utf-8")
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)


@contextmanager
def get_connection() -> Iterable[sqlite3.Connection]:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA foreign_keys = ON")
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    setup_logging()
    with get_connection() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                action TEXT NOT NULL,
                filename TEXT,
                timestamp TEXT NOT NULL,
                username TEXT,
                details TEXT
            );

            CREATE TABLE IF NOT EXISTS statistics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id TEXT,
                scanned_files INTEGER DEFAULT 0,
                encrypted_files INTEGER DEFAULT 0,
                decrypted_files INTEGER DEFAULT 0,
                encryption_time REAL DEFAULT 0,
                decryption_time REAL DEFAULT 0,
                success_rate REAL DEFAULT 0,
                most_file_type TEXT,
                timestamp TEXT NOT NULL,
                username TEXT
            );

            CREATE TABLE IF NOT EXISTS keys (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                key_identifier TEXT UNIQUE NOT NULL,
                creation_time TEXT NOT NULL,
                status TEXT NOT NULL,
                encrypted_key_path TEXT,
                metadata_json TEXT,
                username TEXT
            );

            CREATE TABLE IF NOT EXISTS file_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                key_identifier TEXT,
                original_rel_path TEXT NOT NULL,
                encrypted_rel_path TEXT NOT NULL,
                file_hash TEXT,
                original_size INTEGER,
                original_mtime REAL,
                original_mode INTEGER,
                file_type TEXT,
                status TEXT NOT NULL,
                encrypted_at TEXT,
                decrypted_at TEXT,
                error TEXT,
                FOREIGN KEY (key_identifier) REFERENCES keys(key_identifier)
            );

            CREATE INDEX IF NOT EXISTS idx_logs_timestamp ON logs(timestamp);
            CREATE INDEX IF NOT EXISTS idx_file_records_key ON file_records(key_identifier);
            CREATE INDEX IF NOT EXISTS idx_file_records_status ON file_records(status);
            """
        )


def execute(query: str, params: tuple = ()) -> None:
    with get_connection() as conn:
        conn.execute(query, params)


def fetch_all(query: str, params: tuple = ()) -> List[Dict[str, Any]]:
    with get_connection() as conn:
        rows = conn.execute(query, params).fetchall()
        return [dict(row) for row in rows]


def fetch_one(query: str, params: tuple = ()) -> Optional[Dict[str, Any]]:
    with get_connection() as conn:
        row = conn.execute(query, params).fetchone()
        return dict(row) if row else None


def log_action(action: str, filename: str = "", username: str = "system", details: str = "") -> None:
    timestamp = now_iso()
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO logs(action, filename, timestamp, username, details) VALUES (?, ?, ?, ?, ?)",
            (action, filename, timestamp, username, details),
        )
    logger.info("%s | user=%s | file=%s | %s", action, username, filename, details)


def get_recent_logs(limit: int = 200) -> List[Dict[str, Any]]:
    return fetch_all(
        "SELECT id, action, filename, timestamp, username, details FROM logs ORDER BY id DESC LIMIT ?",
        (limit,),
    )


def add_statistics(
    *,
    run_id: str,
    scanned_files: int = 0,
    encrypted_files: int = 0,
    decrypted_files: int = 0,
    encryption_time: float = 0,
    decryption_time: float = 0,
    success_rate: float = 0,
    most_file_type: str = "",
    username: str = "system",
) -> None:
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO statistics(
                run_id, scanned_files, encrypted_files, decrypted_files,
                encryption_time, decryption_time, success_rate, most_file_type,
                timestamp, username
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                run_id,
                scanned_files,
                encrypted_files,
                decrypted_files,
                encryption_time,
                decryption_time,
                success_rate,
                most_file_type,
                now_iso(),
                username,
            ),
        )


def add_key_record(
    key_identifier: str,
    encrypted_key_path: str,
    metadata: Dict[str, Any],
    username: str,
    status: str = "active",
) -> None:
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO keys(key_identifier, creation_time, status, encrypted_key_path, metadata_json, username)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (key_identifier, now_iso(), status, encrypted_key_path, json.dumps(metadata, indent=2), username),
        )


def update_key_status(key_identifier: str, status: str) -> None:
    execute("UPDATE keys SET status = ? WHERE key_identifier = ?", (status, key_identifier))


def get_key_record(key_identifier: str) -> Optional[Dict[str, Any]]:
    return fetch_one("SELECT * FROM keys WHERE key_identifier = ?", (key_identifier,))


def get_key_records() -> List[Dict[str, Any]]:
    return fetch_all("SELECT * FROM keys ORDER BY id DESC")


def add_file_record(
    *,
    key_identifier: str,
    original_rel_path: str,
    encrypted_rel_path: str,
    file_hash: str,
    original_size: int,
    original_mtime: float,
    original_mode: int,
    file_type: str,
    status: str = "encrypted",
) -> None:
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO file_records(
                key_identifier, original_rel_path, encrypted_rel_path, file_hash,
                original_size, original_mtime, original_mode, file_type,
                status, encrypted_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                key_identifier,
                original_rel_path,
                encrypted_rel_path,
                file_hash,
                original_size,
                original_mtime,
                original_mode,
                file_type,
                status,
                now_iso(),
            ),
        )


def get_file_records(key_identifier: Optional[str] = None, status: Optional[str] = None) -> List[Dict[str, Any]]:
    query = "SELECT * FROM file_records WHERE 1=1"
    params: list[Any] = []
    if key_identifier:
        query += " AND key_identifier = ?"
        params.append(key_identifier)
    if status:
        query += " AND status = ?"
        params.append(status)
    query += " ORDER BY id ASC"
    return fetch_all(query, tuple(params))


def update_file_record_decrypted(record_id: int) -> None:
    execute(
        "UPDATE file_records SET status = 'decrypted', decrypted_at = ?, error = NULL WHERE id = ?",
        (now_iso(), record_id),
    )


def update_file_record_error(record_id: int, error: str) -> None:
    execute("UPDATE file_records SET error = ? WHERE id = ?", (error, record_id))


def summarize_file_types() -> List[Dict[str, Any]]:
    return fetch_all(
        """
        SELECT COALESCE(file_type, 'unknown') AS file_type, COUNT(*) AS count
        FROM file_records
        GROUP BY file_type
        ORDER BY count DESC
        """
    )


def get_statistics_history(limit: int = 100) -> List[Dict[str, Any]]:
    return fetch_all("SELECT * FROM statistics ORDER BY id DESC LIMIT ?", (limit,))


def db_path() -> Path:
    return DB_PATH
