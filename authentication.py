"""Authentication and role-based authorization."""
from __future__ import annotations

import hashlib
import hmac
import secrets
from typing import Dict, List, Optional

import database
from config import DEFAULT_ADMIN_PASSWORD, DEFAULT_ADMIN_USERNAME, PBKDF2_ITERATIONS, PERMISSIONS, ROLE_ADMIN, ROLES
from utils import now_iso


class AuthenticationError(Exception):
    pass


class AuthorizationError(Exception):
    pass


def hash_password(password: str, *, salt: bytes | None = None, iterations: int = PBKDF2_ITERATIONS) -> str:
    if salt is None:
        salt = secrets.token_bytes(16)
    password_bytes = password.encode("utf-8")
    derived = hashlib.pbkdf2_hmac("sha256", password_bytes, salt, iterations)
    return f"pbkdf2_sha256${iterations}${salt.hex()}${derived.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        algorithm, iterations_s, salt_hex, digest_hex = stored_hash.split("$", 3)
        if algorithm != "pbkdf2_sha256":
            return False
        iterations = int(iterations_s)
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(digest_hex)
        actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
        return hmac.compare_digest(actual, expected)
    except Exception:
        return False


def ensure_default_admin() -> None:
    database.init_db()
    existing = database.fetch_one("SELECT id FROM users WHERE username = ?", (DEFAULT_ADMIN_USERNAME,))
    if existing:
        return
    create_user(DEFAULT_ADMIN_USERNAME, DEFAULT_ADMIN_PASSWORD, ROLE_ADMIN, created_by="system", log_creation=False)
    database.log_action(
        "DEFAULT_ADMIN_CREATED",
        username="system",
        details="Default administrator created. Change password after first login.",
    )


def create_user(
    username: str,
    password: str,
    role: str,
    *,
    created_by: str = "system",
    log_creation: bool = True,
) -> int:
    username = username.strip()
    if not username:
        raise ValueError("Username is required")
    if len(password) < 6:
        raise ValueError("Password must be at least 6 characters")
    if role not in ROLES:
        raise ValueError(f"Invalid role: {role}")

    password_hash = hash_password(password)
    with database.get_connection() as conn:
        cur = conn.execute(
            "INSERT INTO users(username, password_hash, role, created_at) VALUES (?, ?, ?, ?)",
            (username, password_hash, role, now_iso()),
        )
        user_id = int(cur.lastrowid)
    if log_creation:
        database.log_action("USER_CREATED", username=created_by, details=f"Created user '{username}' as {role}")
    return user_id


def get_user(username: str) -> Optional[Dict]:
    return database.fetch_one("SELECT id, username, password_hash, role, created_at FROM users WHERE username = ?", (username,))


def authenticate(username: str, password: str) -> Dict:
    user = get_user(username.strip())
    if not user or not verify_password(password, user["password_hash"]):
        database.log_action("FAILED_LOGIN", username=username.strip() or "unknown")
        raise AuthenticationError("Invalid username or password")
    database.log_action("LOGIN", username=user["username"], details=f"Role={user['role']}")
    return {"id": user["id"], "username": user["username"], "role": user["role"], "created_at": user["created_at"]}


def verify_credentials(username: str, password: str) -> bool:
    user = get_user(username.strip())
    return bool(user and verify_password(password, user["password_hash"]))


def logout(username: str) -> None:
    database.log_action("LOGOUT", username=username)


def has_permission(role: str, permission: str) -> bool:
    return permission in PERMISSIONS.get(role, set())


def require_permission(role: str, permission: str) -> None:
    if not has_permission(role, permission):
        raise AuthorizationError(f"Role '{role}' does not have permission: {permission}")


def list_users() -> List[Dict]:
    return database.fetch_all("SELECT id, username, role, created_at FROM users ORDER BY username ASC")


def delete_user(user_id: int, *, deleted_by: str) -> None:
    user = database.fetch_one("SELECT username FROM users WHERE id = ?", (user_id,))
    if not user:
        raise ValueError("User not found")
    if user["username"] == DEFAULT_ADMIN_USERNAME:
        raise ValueError("The default admin account cannot be deleted; change its password instead")
    database.execute("DELETE FROM users WHERE id = ?", (user_id,))
    database.log_action("USER_DELETED", username=deleted_by, details=f"Deleted user '{user['username']}'")


def change_password(username: str, new_password: str, *, changed_by: str) -> None:
    if len(new_password) < 6:
        raise ValueError("Password must be at least 6 characters")
    password_hash = hash_password(new_password)
    database.execute("UPDATE users SET password_hash = ? WHERE username = ?", (password_hash, username))
    database.log_action("PASSWORD_CHANGED", username=changed_by, details=f"Password changed for '{username}'")
