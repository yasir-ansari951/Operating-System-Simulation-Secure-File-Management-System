# User Manual

## Purpose

This application is a safe cybersecurity training simulator. It models the lifecycle of a ransomware incident inside a sandbox folder and then demonstrates authorized recovery.

## Roles

| Role | Access |
|---|---|
| Administrator | Full access: encrypt, decrypt, users, vault, reports, logs, settings |
| Analyst | Dashboard, statistics, logs, reports, Control Panel |
| Student | Dashboard and encryption simulation only |

## Login

Open the app with `python main.py`. Use the default lab administrator credentials on first launch, then change the password.

## Selecting a Sandbox

1. Open **Settings** or **Encrypt**.
2. Click **Select Sandbox Folder**.
3. Pick a folder intended for training data only.

The app validates every file path before processing and skips symlinks.

## Running an Encryption Simulation

1. Open **Encrypt**.
2. Confirm the selected sandbox.
3. Choose a filtering mode:
   - **Encrypt all supported files**
   - **Encrypt selected extensions**
   - **Exclude selected extensions**
4. Click **Start Safe Encryption Simulation**.
5. Review live logs and progress.
6. Copy the displayed Fernet key and key identifier.

The simulator renames encrypted files with `.safeenc` and creates `SAFE_SIMULATION_RANSOM_NOTE.txt` inside the sandbox.

## Recovering Files

1. Log in as an Administrator.
2. Open **Decrypt**.
3. Select the key identifier.
4. Either paste the Fernet key or click **Recover Key from Vault** and enter your administrator password.
5. Enter your user password in the recovery form.
6. Click **Start Authorized Recovery**.

If a restored file name already exists, the app creates a safe `.restored` copy instead of overwriting.

## Vault

The **Vault** page lists encrypted key records. Administrators can:

- Back up selected vault records.
- Recover a key after password verification.

## Control Panel and Mini Taskbar

The **Control Panel** provides read-only operating-system telemetry for training operations:

- CPU usage
- RAM usage
- Application memory usage
- Disk usage for the project volume
- Process count and read-only process table
- Project health for database, logs, vault, reports, and sandbox storage
- Application task event log
- Memory and operations recommendations

The bottom **Mini Taskbar** stays visible throughout the app and shows live CPU, RAM, app memory, process count, current clock, and whether an encryption/recovery task is running.

The **Optimize App Memory Only** button runs Python garbage collection for this simulator process only. It does not modify system memory settings, kill processes, alter services, or change operating-system configuration.

## Reports

Open **Reports** and click **Generate All Reports** to create:

- CSV report
- Excel workbook
- PDF summary

Click **Export Logs** to copy `logs/activity.log` into the reports folder.

## Logs

The **Logs** page shows user logins/logouts, encryption/decryption events, key activity, failed authentication attempts, and errors.

## Safety Notes

- Use a dedicated sandbox folder.
- Do not select system folders or valuable personal data.
- Maintain backups for any classroom exercise.
- The app does not contact networks or provide payment functionality.
