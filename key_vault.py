"""Secure key vault for simulator-generated Fernet keys.

The vault stores simulator keys encrypted with a local master key. This protects
casual viewing of key records while keeping recovery practical for a classroom
lab. It is not intended to be a production key-management system.
"""
from __future__ import annotations

import json
import os
import secrets
import shutil
from pathlib import Path
from typing import Dict, List, Optional

from cryptography.fernet import Fernet, InvalidToken

import database
from config import ROLE_ADMIN, VAULT_DIR, VAULT_MASTER_KEY_PATH
from utils import atomic_write_text, human_timestamp, now_iso, unique_path


class VaultError(Exception):
    pass


class KeyVault:
    def __init__(self, vault_dir: Path = VAULT_DIR):
        self.vault_dir = Path(vault_dir)
        self.vault_dir.mkdir(parents=True, exist_ok=True)
        (self.vault_dir / "backups").mkdir(parents=True, exist_ok=True)
        self.master_key_path = VAULT_MASTER_KEY_PATH
        self._ensure_master_key()

    def _ensure_master_key(self) -> None:
        if self.master_key_path.exists():
            return
        key = Fernet.generate_key()
        self.master_key_path.parent.mkdir(parents=True, exist_ok=True)
        self.master_key_path.write_bytes(key)
        try:
            os.chmod(self.master_key_path, 0o600)
        except OSError:
            pass

    def _master_fernet(self) -> Fernet:
        try:
            key = self.master_key_path.read_bytes().strip()
            return Fernet(key)
        except Exception as exc:
            raise VaultError(f"Unable to load vault master key: {exc}") from exc

    def generate_key_identifier(self) -> str:
        return f"SIM-{human_timestamp().replace('-', '').replace(':', '').replace(' ', '-')}-{secrets.token_hex(3)}"

    def store_key(self, fernet_key: bytes, *, metadata: Dict, username: str) -> str:
        key_identifier = self.generate_key_identifier()
        encrypted_key = self._master_fernet().encrypt(fernet_key).decode("ascii")
        payload = {
            "key_identifier": key_identifier,
            "created_at": now_iso(),
            "encrypted_key": encrypted_key,
            "metadata": metadata,
            "educational_notice": "Simulator key stored for authorized recovery inside the training application.",
        }
        path = self.vault_dir / f"{key_identifier}.keyvault.json"
        atomic_write_text(path, json.dumps(payload, indent=2))
        try:
            os.chmod(path, 0o600)
        except OSError:
            pass
        database.add_key_record(key_identifier, str(path), metadata, username=username, status="active")
        database.log_action("KEY_STORED", filename=path.name, username=username, details=key_identifier)
        return key_identifier

    def decrypt_key(self, key_identifier: str) -> bytes:
        record = database.get_key_record(key_identifier)
        if not record:
            raise VaultError("Key identifier not found")
        path = Path(record.get("encrypted_key_path") or "")
        if not path.exists():
            raise VaultError("Encrypted key vault file is missing")
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            encrypted_key = payload["encrypted_key"].encode("ascii")
            return self._master_fernet().decrypt(encrypted_key)
        except InvalidToken as exc:
            raise VaultError("Vault master key could not decrypt the selected record") from exc
        except Exception as exc:
            raise VaultError(f"Unable to recover key: {exc}") from exc

    def recover_key_authorized(self, key_identifier: str, username: str, password: str) -> bytes:
        import authentication

        user = authentication.get_user(username)
        if not user or user.get("role") != ROLE_ADMIN:
            database.log_action("VAULT_RECOVERY_DENIED", username=username, details=key_identifier)
            raise VaultError("Only Administrators may recover keys from the vault")
        if not authentication.verify_credentials(username, password):
            database.log_action("VAULT_RECOVERY_FAILED", username=username, details=key_identifier)
            raise VaultError("Invalid password for vault recovery")
        key = self.decrypt_key(key_identifier)
        database.log_action("VAULT_KEY_RECOVERED", username=username, details=key_identifier)
        return key

    def backup_key(self, key_identifier: str, username: str) -> Path:
        record = database.get_key_record(key_identifier)
        if not record:
            raise VaultError("Key identifier not found")
        src = Path(record.get("encrypted_key_path") or "")
        if not src.exists():
            raise VaultError("Vault file is missing")
        dest = unique_path(self.vault_dir / "backups" / src.name)
        shutil.copy2(src, dest)
        database.log_action("KEY_BACKUP_CREATED", filename=str(dest), username=username, details=key_identifier)
        return dest

    def list_keys(self) -> List[Dict]:
        return database.get_key_records()

    def mark_recovered(self, key_identifier: str) -> None:
        database.update_key_status(key_identifier, "recovered")
