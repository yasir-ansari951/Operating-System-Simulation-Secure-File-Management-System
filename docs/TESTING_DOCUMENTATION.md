# Testing Documentation

## Safety Test Checklist

| Test | Expected Result |
|---|---|
| Select a sandbox and encrypt sample files | Only files inside sandbox are renamed to `.safeenc` |
| Place a symlink in sandbox pointing outside | Symlink is skipped; external target is unchanged |
| Attempt path traversal through crafted names | Validation blocks resolved paths outside sandbox |
| Use wrong Fernet key for recovery | Recovery aborts before modifying files |
| Use wrong password for recovery | Recovery fails and logs `DECRYPTION_AUTH_FAILED` |
| Recover with valid password/key | Original files are restored and `.safeenc` files removed |
| Generate reports | CSV, Excel, and PDF files are created in `reports/` |
| Login with wrong password | Failure is logged |
| Open Control Panel | CPU/RAM/disk/app-memory/project-health telemetry is displayed read-only |
| Click Optimize App Memory Only | Python GC runs for app process and logs `APP_MEMORY_GC` |
| Run encryption/decryption | Mini Taskbar shows running task and task events are logged |

## Manual Functional Test

1. Install dependencies.
2. Run `python main.py`.
3. Log in as `admin / admin123`.
4. Select the included `sandbox/` folder.
5. Encrypt all supported files.
6. Confirm:
   - `.safeenc` files exist.
   - `SAFE_SIMULATION_RANSOM_NOTE.txt` exists.
   - logs show `FILE_ENCRYPTED` and `ENCRYPTION_COMPLETE`.
7. Recover the key from the vault or paste the displayed key.
8. Decrypt with the correct admin password.
9. Confirm original files are restored.
10. Generate all reports.

## Suggested Automated Smoke Test

From `project/`, run:

```bash
python -m compileall .
python smoke_test.py
```

`smoke_test.py` creates temporary files under the sandbox, encrypts them, decrypts them, and verifies content hashes. It does not access files outside the sandbox.

## Negative Tests

- Delete a vault record and attempt key recovery: app should show a vault error.
- Corrupt a `.safeenc` file and decrypt: app should log a token/decryption error.
- Select Analyst account and try encryption/decryption pages: access should be denied according to role.
