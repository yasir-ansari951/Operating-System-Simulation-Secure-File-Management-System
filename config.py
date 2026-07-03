"""Application configuration for the Advanced Safe Ransomware Simulation.

This file intentionally keeps all application data inside the project directory.
The simulator is designed for education and must never touch paths outside the
user-selected sandbox directory during encryption/decryption operations.
"""
from __future__ import annotations

from pathlib import Path

APP_NAME = "Advanced Safe Ransomware Simulation and Recovery System"
APP_VERSION = "1.0.0"

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "ransomware.db"
LOG_DIR = BASE_DIR / "logs"
VAULT_DIR = BASE_DIR / "vault"
REPORTS_DIR = BASE_DIR / "reports"
DEFAULT_SANDBOX_DIR = BASE_DIR / "sandbox"
SANDBOX_CONFIG_PATH = BASE_DIR / "sandbox_config.json"

ACTIVITY_LOG_PATH = LOG_DIR / "activity.log"
VAULT_MASTER_KEY_PATH = VAULT_DIR / ".vault_master.key"

SUPPORTED_EXTENSIONS = {
    ".txt": "Text",
    ".pdf": "PDF",
    ".docx": "Word document",
    ".xlsx": "Excel workbook",
    ".csv": "CSV",
    ".jpg": "JPEG image",
    ".jpeg": "JPEG image",
    ".png": "PNG image",
}

# The encrypted extension is deliberately benign and simulator-specific.
ENCRYPTED_EXTENSION = ".safeenc"
RANSOM_NOTE_NAME = "SAFE_SIMULATION_RANSOM_NOTE.txt"

EDUCATIONAL_WARNING = (
    "SAFE EDUCATIONAL SIMULATION ONLY: This tool is for cybersecurity training "
    "inside a user-selected sandbox folder. It does not spread, persist, alter "
    "system settings, request payment, or operate outside the sandbox."
)

ROLE_ADMIN = "Administrator"
ROLE_ANALYST = "Analyst"
ROLE_STUDENT = "Student"
ROLES = [ROLE_ADMIN, ROLE_ANALYST, ROLE_STUDENT]

PERMISSIONS = {
    ROLE_ADMIN: {
        "home", "encrypt", "decrypt", "users", "vault", "reports", "logs", "settings", "statistics", "control_panel"
    },
    ROLE_ANALYST: {"home", "reports", "logs", "statistics", "control_panel"},
    ROLE_STUDENT: {"home", "encrypt"},
}

WORKFLOW_STAGES = [
    "File Discovery",
    "Key Generation",
    "Encryption",
    "Ransom Note Generation",
    "Authentication",
    "Recovery",
    "Decryption",
]

DEFAULT_ADMIN_USERNAME = "admin"
DEFAULT_ADMIN_PASSWORD = "admin123"

PBKDF2_ITERATIONS = 260_000
