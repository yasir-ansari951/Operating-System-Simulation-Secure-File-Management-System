"""Safe, sandbox-confined Fernet encryption simulation."""
from __future__ import annotations

import os
import time
import uuid
from collections import Counter
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence

from cryptography.fernet import Fernet

import database
from config import EDUCATIONAL_WARNING, ENCRYPTED_EXTENSION, RANSOM_NOTE_NAME
from key_vault import KeyVault
from utils import (
    atomic_write_bytes,
    atomic_write_text,
    human_timestamp,
    iter_sandbox_files,
    sandbox_relative,
    sha256_file,
    unique_path,
    validate_sandbox_path,
)

ProgressCallback = Optional[Callable[[int, int, str], None]]
MessageCallback = Optional[Callable[[str], None]]
StageCallback = Optional[Callable[[str, int], None]]


class EncryptionSimulationError(Exception):
    pass


class SafeEncryptor:
    """Encrypt supported files inside one sandbox directory only."""

    def __init__(self, sandbox: str | Path, username: str = "system"):
        self.sandbox = Path(sandbox).expanduser().resolve()
        self.username = username
        validate_sandbox_path(self.sandbox, self.sandbox, must_exist=True)

    def _log(self, callback: MessageCallback, message: str) -> None:
        if callback:
            callback(message)

    def _stage(self, callback: StageCallback, stage: str, percent: int) -> None:
        if callback:
            callback(stage, percent)

    def _generate_ransom_note(self, encrypted_files: int, key_identifier: str) -> Path:
        note_path = validate_sandbox_path(self.sandbox, self.sandbox / RANSOM_NOTE_NAME)
        note = f"""
{EDUCATIONAL_WARNING}

SIMULATED RANSOM NOTE - TRAINING ONLY
====================================
Timestamp: {human_timestamp()}
Encrypted files in sandbox: {encrypted_files}
Key identifier: {key_identifier}

What happened?
This application safely simulated the file-encryption stage of a ransomware
incident inside this sandbox directory only. No network activity, persistence,
payment workflow, or system modification was performed.

Recovery instructions:
1. Return to the simulator application.
2. Open the Decrypt/Recovery page as an authorized Administrator.
3. Enter the user password and the displayed Fernet key, or recover the key
   from the local training vault using the key identifier above.
4. Run recovery to restore the original files.

Simulation notice:
This note exists solely to teach incident-response workflow and safe recovery.
Do not use this software on folders containing valuable data unless you have a
backup and explicit authorization.
""".strip()
        atomic_write_text(note_path, note + "\n")
        return note_path

    def encrypt_files(
        self,
        *,
        filter_mode: str = "all",
        selected_extensions: Optional[Sequence[str]] = None,
        exclude_extensions: Optional[Sequence[str]] = None,
        progress_callback: ProgressCallback = None,
        stage_callback: StageCallback = None,
        log_callback: MessageCallback = None,
    ) -> Dict:
        self._stage(stage_callback, "File Discovery", 5)
        files = list(
            iter_sandbox_files(
                self.sandbox,
                filter_mode=filter_mode,
                selected_extensions=selected_extensions,
                exclude_extensions=exclude_extensions,
            )
        )
        total = len(files)
        if total == 0:
            database.log_action("ENCRYPTION_SKIPPED", username=self.username, details="No supported files found")
            raise EncryptionSimulationError("No supported plaintext files were found in the selected sandbox.")

        self._log(log_callback, f"Discovered {total} supported files inside sandbox only.")
        self._stage(stage_callback, "Key Generation", 15)
        fernet_key = Fernet.generate_key()
        fernet = Fernet(fernet_key)
        run_id = str(uuid.uuid4())
        key_identifier = KeyVault().store_key(
            fernet_key,
            metadata={
                "run_id": run_id,
                "sandbox": str(self.sandbox),
                "planned_file_count": total,
                "filter_mode": filter_mode,
            },
            username=self.username,
        )
        self._log(log_callback, f"Generated unique Fernet key and stored encrypted key record: {key_identifier}")

        encrypted_count = 0
        error_count = 0
        file_type_counter: Counter[str] = Counter()
        start = time.perf_counter()
        self._stage(stage_callback, "Encryption", 25)

        for index, file_path in enumerate(files, start=1):
            try:
                validate_sandbox_path(self.sandbox, file_path, must_exist=True)
                stat = file_path.stat()
                original_hash = sha256_file(file_path)
                original_rel = str(file_path.relative_to(self.sandbox))
                file_type = file_path.suffix.lower()
                encrypted_path = unique_path(file_path.with_name(file_path.name + ENCRYPTED_EXTENSION))
                encrypted_path = validate_sandbox_path(self.sandbox, encrypted_path)

                plaintext = file_path.read_bytes()
                token = fernet.encrypt(plaintext)
                atomic_write_bytes(encrypted_path, token)

                # Preserve metadata on encrypted artifact where the platform allows it.
                try:
                    os.utime(encrypted_path, (stat.st_atime, stat.st_mtime))
                    os.chmod(encrypted_path, stat.st_mode)
                except OSError:
                    pass

                # Remove the original only after encrypted data is safely written.
                validate_sandbox_path(self.sandbox, file_path, must_exist=True)
                file_path.unlink()

                encrypted_rel = sandbox_relative(self.sandbox, encrypted_path)
                database.add_file_record(
                    key_identifier=key_identifier,
                    original_rel_path=original_rel,
                    encrypted_rel_path=encrypted_rel,
                    file_hash=original_hash,
                    original_size=stat.st_size,
                    original_mtime=stat.st_mtime,
                    original_mode=stat.st_mode,
                    file_type=file_type,
                )
                database.log_action("FILE_ENCRYPTED", filename=original_rel, username=self.username, details=key_identifier)
                encrypted_count += 1
                file_type_counter[file_type] += 1
                self._log(log_callback, f"Encrypted: {original_rel}")
            except Exception as exc:  # keep simulation resilient and log per-file errors
                error_count += 1
                database.log_action("ENCRYPTION_ERROR", filename=str(file_path), username=self.username, details=str(exc))
                self._log(log_callback, f"ERROR encrypting {file_path.name}: {exc}")
            finally:
                if progress_callback:
                    progress_callback(index, total, file_path.name)

        duration = time.perf_counter() - start
        self._stage(stage_callback, "Ransom Note Generation", 90)
        note_path = self._generate_ransom_note(encrypted_count, key_identifier)
        database.log_action("RANSOM_NOTE_CREATED", filename=str(note_path.name), username=self.username, details=key_identifier)
        self._log(log_callback, f"Generated educational simulation note: {note_path.name}")

        most_type = file_type_counter.most_common(1)[0][0] if file_type_counter else ""
        success_rate = (encrypted_count / total * 100) if total else 0
        database.add_statistics(
            run_id=run_id,
            scanned_files=total,
            encrypted_files=encrypted_count,
            decrypted_files=0,
            encryption_time=duration,
            success_rate=success_rate,
            most_file_type=most_type,
            username=self.username,
        )
        database.log_action(
            "ENCRYPTION_COMPLETE",
            username=self.username,
            details=f"run_id={run_id}; key={key_identifier}; encrypted={encrypted_count}; errors={error_count}",
        )
        self._stage(stage_callback, "Encryption Complete", 100)
        return {
            "run_id": run_id,
            "key_identifier": key_identifier,
            "fernet_key": fernet_key.decode("ascii"),
            "scanned_files": total,
            "encrypted_files": encrypted_count,
            "errors": error_count,
            "duration": duration,
            "ransom_note": str(note_path),
            "success_rate": success_rate,
        }
