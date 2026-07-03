# Installation Guide

## Prerequisites

- Python 3.12 or newer recommended.
- PySide6 is used for the professional dark desktop UI and is installed from `requirements.txt`.
- On minimal Linux systems, install Qt runtime libraries first, for example:

```bash
sudo apt update
sudo apt install -y libxkbcommon0 libxkbcommon-x11-0 libxcb-cursor0 libxcb-xinerama0 libxcb-randr0 libxcb-icccm4 libxcb-image0 libxcb-keysyms1 libxcb-render-util0
```

## Setup

```bash
cd project
python -m venv .venv
```

Activate the environment:

```bash
# Linux/macOS
source .venv/bin/activate

# Windows PowerShell
.venv\Scripts\Activate.ps1

# Windows Command Prompt
.venv\Scripts\activate.bat
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Run the app:

```bash
python main.py
```

## First Login

Default lab credentials:

- Username: `admin`
- Password: `admin123`

Create additional Analyst and Student accounts from the **Users** page.

## Files Created at Runtime

- `ransomware.db` — SQLite database.
- `logs/activity.log` — activity log.
- `vault/.vault_master.key` — local training vault master key.
- `vault/*.keyvault.json` — encrypted simulator key records.
- `reports/*` — generated reports.

## Troubleshooting

- **PySide6 import error:** run `pip install -r requirements.txt` in the project virtual environment.
- **Excel report error:** ensure `openpyxl` is installed from `requirements.txt`.
- **Matplotlib backend issue:** reinstall `matplotlib` and `PySide6` from `requirements.txt`.
- **Permission denied in sandbox:** choose a writable folder owned by the current user.
