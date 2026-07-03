"""Safe, sandbox-confined Fernet decryption/recovery simulation."""
from __future__ import annotations

import os
import time
import uuid
from pathlib import Path
from typing import Callable, Dict, List, Optional

from cryptography.fernet import Fernet, InvalidToken

import authentication
import database
from config import ENCRYPTED_EXTENSION
from key_vault import KeyVault
from utils import (
    atomic_write_bytes,
    iter_encrypted_files,
    sandbox_relative,
    unique_path,
    validate_sandbox_path,
)

ProgressCallback = Optional[Callable[[int, int, str], None]]
MessageCallback = Optional[Callable[[str], None]]
StageCallback = Optional[Callable[[str, int], None]]


class DecryptionSimulationError(Exception):
    pass


class SafeDecryptor:
    """Restore simulator-encrypted files inside one sandbox directory only."""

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

    def _records_for_recovery(self, key_identifier: Optional[str]) -> List[Dict]:
        records = database.get_file_records(key_identifier=key_identifier, status="encrypted")
        if records:
            return records
        # Fallback supports demos where DB records were deleted but encrypted
        # files still exist. Original paths are inferred by removing .safeenc.
        fallback = []
        for index, encrypted_path in enumerate(iter_encrypted_files(self.sandbox), start=1):
            rel = str(encrypted_path.relative_to(self.sandbox))
            if rel.endswith(ENCRYPTED_EXTENSION):
                original_rel = rel[: -len(ENCRYPTED_EXTENSION)]
            else:
                original_rel = rel + ".restored"
            fallback.append(
                {
                    "id": None,
                    "key_identifier": key_identifier or "manual",
                    "original_rel_path": original_rel,
                    "encrypted_rel_path": rel,
                    "original_mtime": None,
                    "original_mode": None,
                }
            )
        return fallback

    def _build_fernet(self, key_text: str) -> Fernet:
        try:
            return Fernet(key_text.strip().encode("ascii"))
        except Exception as exc:
            raise DecryptionSimulationError("Invalid Fernet key format") from exc

    def decrypt_files(
        self,
        *,
        key_text: str,
        password: str,
        key_identifier: Optional[str] = None,
        progress_callback: ProgressCallback = None,
        stage_callback: StageCallback = None,
        log_callback: MessageCallback = None,
    ) -> Dict:
        self._stage(stage_callback, "Authentication", 10)
        if not authentication.verify_credentials(self.username, password):
            database.log_action("DECRYPTION_AUTH_FAILED", username=self.username)
            raise DecryptionSimulationError("Wrong password. Recovery requires a valid user password.")

        fernet = self._build_fernet(key_text)
        self._stage(stage_callback, "Recovery", 20)
        records = self._records_for_recovery(key_identifier)
        total = len(records)
        if total == 0:
            database.log_action("DECRYPTION_SKIPPED", username=self.username, details="No encrypted files found")
            raise DecryptionSimulationError("No simulator-encrypted files were found in the selected sandbox.")

        # Validate key before modifying anything by decrypting the first readable token.
        first_token = None
        first_path = None
        for record in records:
            try:
                candidate = validate_sandbox_path(self.sandbox, self.sandbox / record["encrypted_rel_path"], must_exist=True)
                if candidate.exists():
                    first_path = candidate
                    first_token = candidate.read_bytes()
                    break
            except Exception:
                continue
        if first_token is None:
            raise DecryptionSimulationError("Encrypted files listed in the database are missing.")
        try:
            fernet.decrypt(first_token)
        except InvalidToken as exc:
            database.log_action("DECRYPTION_INVALID_KEY", filename=str(first_path), username=self.username)
            raise DecryptionSimulationError("Invalid key for the selected encrypted files.") from exc

        run_id = str(uuid.uuid4())
        decrypted_count = 0
        error_count = 0
        start = time.perf_counter()
        self._stage(stage_callback, "Decryption", 35)

        for index, record in enumerate(records, start=1):
            encrypted_path = None
            try:
                encrypted_path = validate_sandbox_path(
                    self.sandbox, self.sandbox / record["encrypted_rel_path"], must_exist=True
                )
                token = encrypted_path.read_bytes()
                plaintext = fernet.decrypt(token)

                output_path = validate_sandbox_path(self.sandbox, self.sandbox / record["original_rel_path"])
                if output_path.exists():
                    output_path = unique_path(output_path.with_name(output_path.name + ".restored"))
                    output_path = validate_sandbox_path(self.sandbox, output_path)
                atomic_write_bytes(output_path, plaintext)

                if record.get("original_mtime") is not None:
                    try:
                        os.utime(output_path, (float(record["original_mtime"]), float(record["original_mtime"])))
                    except OSError:
                        pass
                if record.get("original_mode") is not None:
                    try:
                        os.chmod(output_path, int(record["original_mode"]))
                    except OSError:
                        pass

                validate_sandbox_path(self.sandbox, encrypted_path, must_exist=True)
                encrypted_path.unlink()

                if record.get("id") is not None:
                    database.update_file_record_decrypted(int(record["id"]))
                rel_out = sandbox_relative(self.sandbox, output_path)
                database.log_action("FILE_DECRYPTED", filename=rel_out, username=self.username, details=key_identifier or "manual")
                decrypted_count += 1
                self._log(log_callback, f"Restored: {rel_out}")
            except InvalidToken as exc:
                error_count += 1
                if record.get("id") is not None:
                    database.update_file_record_error(int(record["id"]), "Invalid key/token")
                database.log_action("DECRYPTION_INVALID_TOKEN", filename=str(encrypted_path), username=self.username)
                self._log(log_callback, f"ERROR decrypting {record['encrypted_rel_path']}: invalid key/token")
            except Exception as exc:
                error_count += 1
                if record.get("id") is not None:
                    database.update_file_record_error(int(record["id"]), str(exc))
                database.log_action("DECRYPTION_ERROR", filename=str(encrypted_path or record), username=self.username, details=str(exc))
                self._log(log_callback, f"ERROR decrypting {record['encrypted_rel_path']}: {exc}")
            finally:
                if progress_callback:
                    progress_callback(index, total, record.get("encrypted_rel_path", ""))

        duration = time.perf_counter() - start
        success_rate = (decrypted_count / total * 100) if total else 0
        database.add_statistics(
            run_id=run_id,
            scanned_files=total,
            encrypted_files=0,
            decrypted_files=decrypted_count,
            decryption_time=duration,
            success_rate=success_rate,
            username=self.username,
        )
        if key_identifier and decrypted_count > 0:
            remaining = database.get_file_records(key_identifier=key_identifier, status="encrypted")
            if not remaining:
                KeyVault().mark_recovered(key_identifier)
        database.log_action(
            "DECRYPTION_COMPLETE",
            username=self.username,
            details=f"run_id={run_id}; key={key_identifier or 'manual'}; decrypted={decrypted_count}; errors={error_count}",
        )
        self._stage(stage_callback, "Decryption Complete", 100)
        return {
            "run_id": run_id,
            "decrypted_files": decrypted_count,
            "errors": error_count,
            "duration": duration,
            "success_rate": success_rate,
        }
