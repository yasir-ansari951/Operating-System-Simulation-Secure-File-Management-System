# Advanced Safe Ransomware Simulation and Recovery System

A Python/PySide6 professional dark-theme desktop application for **ethical cybersecurity education**. It contains no Tkinter, CustomTkinter, Gradio, or web-dashboard UI code. It demonstrates sandbox-confined file discovery, Fernet encryption, simulated ransom-note generation, authentication, key-vault recovery, decryption, logging, SQLite persistence, reports, and statistics dashboards.

> **Safety notice:** This is a safe simulator. It operates only inside a user-selected sandbox folder, skips symlinks, validates resolved paths, does not spread across networks, does not self-replicate, does not alter operating-system settings, and includes no payment, cryptocurrency, persistence, registry, startup, or real-world ransomware functionality.

## Features

- Sandbox folder selection and strict path validation.
- Supported training file types: `txt`, `pdf`, `docx`, `xlsx`, `csv`, `jpg`, `jpeg`, `png`.
- Fernet encryption using the `cryptography` package.
- Decryption/recovery requiring a valid application password and Fernet key.
- Simulated educational ransom note generated only inside the sandbox.
- Role-based login system:
  - **Administrator:** full access.
  - **Analyst:** logs, reports, statistics, Control Panel telemetry.
  - **Student:** run encryption simulations only.
- PBKDF2-HMAC-SHA256 password hashing with per-user salts.
- Encrypted local key vault with key backup and administrator recovery.
- File-type include/exclude checkboxes.
- Professional PySide6 dark dashboard with summary cards, workflow visualization, progress bars, live logs, and Matplotlib charts.
- Control Panel with read-only CPU, memory, disk, process, project-health, and app-memory telemetry.
- Mini Taskbar with live CPU/RAM/app-memory/process count, clock, and running simulation task status.
- Application-only memory optimization through Python garbage collection; no OS process or system memory modification.
- SQLite database and activity log at `logs/activity.log`.
- CSV, Excel, and PDF report generation.

## Project Structure

```text
project/
├── main.py
├── gui.py
├── encryption.py
├── decryption.py
├── authentication.py
├── user_management.py
├── key_vault.py
├── statistics.py
├── reports.py
├── control_panel.py
├── system_monitor.py
├── database.py
├── config.py
├── utils.py
├── schema.sql
├── requirements.txt
├── ransomware.db              # created on first launch
├── logs/
├── vault/
├── reports/
├── sandbox/
│   └── sample files
└── docs/
    ├── INSTALLATION_GUIDE.md
    ├── USER_MANUAL.md
    ├── TESTING_DOCUMENTATION.md
    └── UML_DIAGRAMS.md
```

## Quick Start

```bash
cd project
python -m venv .venv
# Windows: .venv\Scripts\activate
source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

Initial lab administrator account:

- Username: `admin`
- Password: `admin123`

Change the default password after first login.

## Typical Training Flow

1. Launch the app and log in as Administrator.
2. Open **Settings** or **Encrypt** and select the `sandbox/` folder.
3. Open **Encrypt**, choose file-type filters, and start the safe simulation.
4. Copy the displayed Fernet key and note the key identifier.
5. Inspect generated `.safeenc` files and the `SAFE_SIMULATION_RANSOM_NOTE.txt` file inside the sandbox.
6. Open **Decrypt**, provide your password and the Fernet key, and run recovery.
7. Review **Dashboard**, **Logs**, **Vault**, and **Reports**.

## Safety Design

The simulator uses several guardrails:

- All encrypt/decrypt operations call `validate_sandbox_path()` before file access.
- Directory traversal and symlink escapes are blocked.
- `os.walk(..., followlinks=False)` is used and symlink files/directories are skipped.
- Only whitelisted extensions are processed.
- Existing files are not overwritten during recovery; conflicting paths are restored with a `.restored` suffix.
- No network APIs, persistence, registry edits, startup entries, subprocess spreading, or payment code exists.

## Database

The SQLite schema is provided in [`schema.sql`](schema.sql). The database is initialized automatically on first launch.

## Reports

Reports are written to `reports/`:

- CSV report
- Excel workbook
- PDF summary with charts
- Exported activity log

## Documentation

- [Installation Guide](docs/INSTALLATION_GUIDE.md)
- [User Manual](docs/USER_MANUAL.md)
- [Testing Documentation](docs/TESTING_DOCUMENTATION.md)
- [UML Diagrams](docs/UML_DIAGRAMS.md)

## Disclaimer

Use only in authorized lab environments. Do not point the sandbox at valuable data unless you have backups and permission. This software is intended solely for education and defensive cybersecurity training.
