"""User-management service wrappers used by the GUI."""
from __future__ import annotations

from typing import Dict, List

import authentication
from config import ROLE_ADMIN


class UserManagementError(Exception):
    pass


class UserManager:
    def __init__(self, current_user: Dict):
        self.current_user = current_user

    def _require_admin(self) -> None:
        authentication.require_permission(self.current_user["role"], "users")

    def list_users(self) -> List[Dict]:
        self._require_admin()
        return authentication.list_users()

    def add_user(self, username: str, password: str, role: str) -> int:
        self._require_admin()
        return authentication.create_user(username, password, role, created_by=self.current_user["username"])

    def delete_user(self, user_id: int) -> None:
        self._require_admin()
        authentication.delete_user(user_id, deleted_by=self.current_user["username"])

    def change_password(self, username: str, password: str) -> None:
        self._require_admin()
        authentication.change_password(username, password, changed_by=self.current_user["username"])
