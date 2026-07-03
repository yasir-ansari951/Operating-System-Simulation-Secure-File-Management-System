"""Sandbox-only smoke test for encryption/decryption logic.

Run from project directory with:
    python smoke_test.py
"""
from __future__ import annotations

import shutil
from pathlib import Path

import authentication
import database
from config import DEFAULT_SANDBOX_DIR, ROLE_ADMIN
from decryption import SafeDecryptor
from encryption import SafeEncryptor
from utils import ensure_app_directories, sha256_file


def main() -> None:
    ensure_app_directories()
    database.init_db()
    authentication.ensure_default_admin()

    username = "_smoke_admin"
    password = "smoke123"
    if not authentication.get_user(username):
        authentication.create_user(username, password, ROLE_ADMIN, created_by="smoke_test")

    sandbox = DEFAULT_SANDBOX_DIR / "smoke_test"
    if sandbox.exists():
        shutil.rmtree(sandbox)
    sandbox.mkdir(parents=True)
    (sandbox / "alpha.txt").write_text("alpha training file", encoding="utf-8")
    (sandbox / "data.csv").write_text("name,value\na,1\n", encoding="utf-8")
    original_hashes = {p.name: sha256_file(p) for p in sandbox.iterdir() if p.is_file()}

    enc = SafeEncryptor(sandbox, username=username).encrypt_files()
    assert enc["encrypted_files"] == 2, enc
    assert any(p.name.endswith(".safeenc") for p in sandbox.iterdir())

    dec = SafeDecryptor(sandbox, username=username).decrypt_files(
        key_text=enc["fernet_key"],
        password=password,
        key_identifier=enc["key_identifier"],
    )
    assert dec["decrypted_files"] == 2, dec

    for filename, digest in original_hashes.items():
        restored = sandbox / filename
        assert restored.exists(), f"missing {filename}"
        assert sha256_file(restored) == digest, f"hash mismatch for {filename}"

    print("Smoke test passed: sandbox-only encrypt/decrypt cycle completed.")


if __name__ == "__main__":
    main()
