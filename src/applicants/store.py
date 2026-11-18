"""Penyimpanan akun pelamar dan sesinya: PostgreSQL bila tersedia, selain itu memori.

Akun pelamar sengaja terpisah dari akun HR/admin (tabel, cookie, dan route sendiri).
Email tidak disimpan apa adanya: yang disimpan hanya sidik HMAC untuk mencari akun.
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
import threading
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional

SESSION_TTL = timedelta(days=7)


@dataclass(frozen=True)
class Applicant:
    id: int
    display_name: str
    password_hash: str = ""

    def public(self) -> dict:
        return {"display_name": self.display_name}


def email_key(email: str) -> str:
    """Sidik email (huruf kecil) untuk pencarian akun; kunci memakai PII_ENCRYPTION_KEY bila ada."""
    from src.storage.postgres import pii_key

    return hmac.new(pii_key().encode(), email.strip().lower().encode(), hashlib.sha256).hexdigest()


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _now() -> datetime:
    return datetime.now(timezone.utc)


class MemoryApplicantStore:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._applicants: Dict[int, tuple] = {}  # id -> (email_key, Applicant)
        self._sessions: Dict[str, tuple] = {}
        self._links: Dict[str, int] = {}
        self.consents: Dict[int, tuple] = {}  # id -> (versi teks, waktu)

    def create(self, key: str, display_name: str, password_hash: str, consent_version: str) -> Applicant:
        with self._lock:
            if any(k == key for k, _ in self._applicants.values()):
                raise ValueError("Email sudah terdaftar.")
            applicant = Applicant(len(self._applicants) + 1, display_name, password_hash)
            self._applicants[applicant.id] = (key, applicant)
            self.consents[applicant.id] = (consent_version, _now())
            return applicant

    def get_by_key(self, key: str) -> Optional[Applicant]:
        with self._lock:
            return next((a for k, a in self._applicants.values() if k == key), None)

    def create_session(self, applicant_id: int) -> str:
        token = secrets.token_urlsafe(32)
        with self._lock:
            self._sessions[_token_hash(token)] = (applicant_id, _now() + SESSION_TTL)
        return token

    def applicant_for_token(self, token: str) -> Optional[Applicant]:
        with self._lock:
            entry = self._sessions.get(_token_hash(token))
            if not entry or entry[1] <= _now():
                return None
            found = self._applicants.get(entry[0])
            return found[1] if found else None

    def delete_session(self, token: str) -> None:
        with self._lock:
            self._sessions.pop(_token_hash(token), None)

    def link_application(self, applicant_id: int, application_id: str) -> None:
        with self._lock:
            self._links[application_id] = applicant_id

    def application_ids(self, applicant_id: int) -> List[str]:
        with self._lock:
            return [a for a, owner in self._links.items() if owner == applicant_id]


class PostgresApplicantStore:
    def __init__(self, pool) -> None:
        self._pool = pool

    def create(self, key: str, display_name: str, password_hash: str, consent_version: str) -> Applicant:
        with self._pool.connection() as conn:
            row = conn.execute(
                "INSERT INTO applicants (email_key, display_name, password_hash, consent_version, consent_at) "
                "VALUES (%s, %s, %s, %s, now()) ON CONFLICT (email_key) DO NOTHING RETURNING id",
                (key, display_name, password_hash, consent_version),
            ).fetchone()
        if not row:
            raise ValueError("Email sudah terdaftar.")
        return Applicant(row[0], display_name, password_hash)

    def get_by_key(self, key: str) -> Optional[Applicant]:
        with self._pool.connection() as conn:
            row = conn.execute(
                "SELECT id, display_name, password_hash FROM applicants WHERE email_key = %s", (key,)
            ).fetchone()
        return Applicant(row[0], row[1], row[2]) if row else None

    def create_session(self, applicant_id: int) -> str:
        token = secrets.token_urlsafe(32)
        with self._pool.connection() as conn:
            conn.execute("DELETE FROM applicant_sessions WHERE expires_at <= now()")
            conn.execute(
                "INSERT INTO applicant_sessions (token_hash, applicant_id, expires_at) VALUES (%s, %s, %s)",
                (_token_hash(token), applicant_id, _now() + SESSION_TTL),
            )
            conn.execute("UPDATE applicants SET last_login_at = now() WHERE id = %s", (applicant_id,))
        return token

    def applicant_for_token(self, token: str) -> Optional[Applicant]:
        with self._pool.connection() as conn:
            row = conn.execute(
                "SELECT a.id, a.display_name FROM applicant_sessions s JOIN applicants a ON a.id = s.applicant_id "
                "WHERE s.token_hash = %s AND s.expires_at > now()",
                (_token_hash(token),),
            ).fetchone()
        return Applicant(row[0], row[1]) if row else None

    def delete_session(self, token: str) -> None:
        with self._pool.connection() as conn:
            conn.execute("DELETE FROM applicant_sessions WHERE token_hash = %s", (_token_hash(token),))

    def link_application(self, applicant_id: int, application_id: str) -> None:
        with self._pool.connection() as conn:
            conn.execute(
                "INSERT INTO applicant_applications (application_id, applicant_id) VALUES (%s, %s) "
                "ON CONFLICT (application_id) DO NOTHING",
                (application_id, applicant_id),
            )

    def application_ids(self, applicant_id: int) -> List[str]:
        with self._pool.connection() as conn:
            rows = conn.execute(
                "SELECT application_id FROM applicant_applications WHERE applicant_id = %s ORDER BY created_at DESC",
                (applicant_id,),
            ).fetchall()
        return [r[0] for r in rows]


def build_applicant_store():
    from src.storage.repository import db_pool

    return PostgresApplicantStore(db_pool) if db_pool is not None else MemoryApplicantStore()


applicant_store = build_applicant_store()
