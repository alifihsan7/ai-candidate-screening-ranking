"""Penyimpanan akun dan sesi: PostgreSQL bila tersedia, selain itu memori."""

from __future__ import annotations

import hashlib
import secrets
import threading
from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional

SESSION_TTL = timedelta(hours=12)
# Satu peran: HR (breakdown 2.4; peran admin sudah digabung ke HR)
ROLES = ("hr",)


@dataclass(frozen=True)
class User:
    id: int
    username: str
    display_name: str
    role: str
    is_active: bool
    password_hash: str = ""

    def public(self) -> dict:
        return {"username": self.username, "display_name": self.display_name or self.username, "role": self.role}


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _now() -> datetime:
    return datetime.now(timezone.utc)


class MemoryAuthStore:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._users: Dict[int, User] = {}
        self._sessions: Dict[str, tuple] = {}
        self.contact_log: List[tuple] = []

    def create_user(self, username: str, password_hash: str, role: str, display_name: str = "") -> User:
        with self._lock:
            if any(u.username == username for u in self._users.values()):
                raise ValueError(f"Username '{username}' sudah dipakai.")
            user = User(len(self._users) + 1, username, display_name, role, True, password_hash)
            self._users[user.id] = user
            return user

    def set_password(self, username: str, password_hash: str) -> bool:
        with self._lock:
            for uid, user in self._users.items():
                if user.username == username:
                    self._users[uid] = replace(user, password_hash=password_hash)
                    self._sessions = {k: v for k, v in self._sessions.items() if v[0] != uid}
                    return True
        return False

    def get_by_username(self, username: str) -> Optional[User]:
        with self._lock:
            return next((u for u in self._users.values() if u.username == username), None)

    def create_session(self, user_id: int) -> str:
        token = secrets.token_urlsafe(32)
        with self._lock:
            self._sessions[_token_hash(token)] = (user_id, _now() + SESSION_TTL)
        return token

    def user_for_token(self, token: str) -> Optional[User]:
        with self._lock:
            entry = self._sessions.get(_token_hash(token))
            if not entry or entry[1] <= _now():
                return None
            user = self._users.get(entry[0])
            return user if user and user.is_active else None

    def delete_session(self, token: str) -> None:
        with self._lock:
            self._sessions.pop(_token_hash(token), None)

    def mark_login(self, user_id: int) -> None:
        return None

    def log_contact_access(self, application_id: str, user_id: int, kind: str = "kontak") -> None:
        with self._lock:
            self.contact_log.append((application_id, user_id, kind))


class PostgresAuthStore:
    def __init__(self, pool) -> None:
        self._pool = pool

    @staticmethod
    def _user(row) -> User:
        return User(row[0], row[1], row[2], row[3], row[4], row[5])

    _COLUMNS = "id, username, display_name, role, is_active, password_hash"

    def create_user(self, username: str, password_hash: str, role: str, display_name: str = "") -> User:
        with self._pool.connection() as conn:
            if conn.execute("SELECT 1 FROM users WHERE username = %s", (username,)).fetchone():
                raise ValueError(f"Username '{username}' sudah dipakai.")
            row = conn.execute(
                f"INSERT INTO users (username, display_name, role, password_hash) VALUES (%s, %s, %s, %s) "
                f"RETURNING {self._COLUMNS}",
                (username, display_name, role, password_hash),
            ).fetchone()
        return self._user(row)

    def set_password(self, username: str, password_hash: str) -> bool:
        with self._pool.connection() as conn:
            row = conn.execute(
                "UPDATE users SET password_hash = %s WHERE username = %s RETURNING id", (password_hash, username)
            ).fetchone()
            if row:
                conn.execute("DELETE FROM sessions WHERE user_id = %s", (row[0],))
        return bool(row)

    def get_by_username(self, username: str) -> Optional[User]:
        with self._pool.connection() as conn:
            row = conn.execute(f"SELECT {self._COLUMNS} FROM users WHERE username = %s", (username,)).fetchone()
        return self._user(row) if row else None

    def create_session(self, user_id: int) -> str:
        token = secrets.token_urlsafe(32)
        with self._pool.connection() as conn:
            conn.execute("DELETE FROM sessions WHERE expires_at <= now()")
            conn.execute(
                "INSERT INTO sessions (token_hash, user_id, expires_at) VALUES (%s, %s, %s)",
                (_token_hash(token), user_id, _now() + SESSION_TTL),
            )
        return token

    def user_for_token(self, token: str) -> Optional[User]:
        with self._pool.connection() as conn:
            row = conn.execute(
                f"SELECT {', '.join('u.' + c.strip() for c in self._COLUMNS.split(','))} "
                "FROM sessions s JOIN users u ON u.id = s.user_id "
                "WHERE s.token_hash = %s AND s.expires_at > now() AND u.is_active",
                (_token_hash(token),),
            ).fetchone()
        return self._user(row) if row else None

    def delete_session(self, token: str) -> None:
        with self._pool.connection() as conn:
            conn.execute("DELETE FROM sessions WHERE token_hash = %s", (_token_hash(token),))

    def mark_login(self, user_id: int) -> None:
        with self._pool.connection() as conn:
            conn.execute("UPDATE users SET last_login_at = now() WHERE id = %s", (user_id,))

    def log_contact_access(self, application_id: str, user_id: int, kind: str = "kontak") -> None:
        with self._pool.connection() as conn:
            conn.execute(
                "INSERT INTO contact_access_log (application_id, user_id, kind) VALUES (%s, %s, %s)",
                (application_id, user_id, kind),
            )


def build_auth_store():
    from src.storage.repository import db_pool

    return PostgresAuthStore(db_pool) if db_pool is not None else MemoryAuthStore()


auth_store = build_auth_store()
