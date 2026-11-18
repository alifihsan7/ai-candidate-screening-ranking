"""Endpoint login HR/admin dan dependensi pemeriksaan peran."""

from __future__ import annotations

import threading
import time
from typing import Callable, Dict, List, Optional
from urllib.parse import urlparse

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, Field

from src.auth.passwords import DUMMY_HASH, verify_password
from src.auth.store import SESSION_TTL, User, auth_store

COOKIE_NAME = "cs_session"
MAX_FAILURES = 5
FAILURE_WINDOW_SECONDS = 15 * 60

router = APIRouter(prefix="/api/v1/auth", tags=["Login HR/Admin"])

_failures: Dict[str, List[float]] = {}
_failures_lock = threading.Lock()


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=1, max_length=100)
    password: str = Field(..., min_length=1, max_length=200)


def _client_key(request: Request, username: str) -> str:
    ip = request.client.host if request.client else "?"
    return f"{username.strip().lower()}|{ip}"


def _recent_failures(key: str) -> List[float]:
    cutoff = time.monotonic() - FAILURE_WINDOW_SECONDS
    with _failures_lock:
        _failures[key] = [t for t in _failures.get(key, []) if t > cutoff]
        return _failures[key]


def _is_https(request: Request) -> bool:
    return request.url.scheme == "https" or request.headers.get("x-forwarded-proto", "") == "https"


@router.post("/login")
def login(req: LoginRequest, request: Request, response: Response) -> dict:
    key = _client_key(request, req.username)
    if len(_recent_failures(key)) >= MAX_FAILURES:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Terlalu banyak percobaan masuk. Coba lagi dalam 15 menit.",
        )

    user = auth_store.get_by_username(req.username.strip())
    ok = verify_password(req.password, user.password_hash if user else DUMMY_HASH)
    if not user or not ok or not user.is_active:
        with _failures_lock:
            _failures.setdefault(key, []).append(time.monotonic())
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Username atau kata sandi salah.")

    with _failures_lock:
        _failures.pop(key, None)
    token = auth_store.create_session(user.id)
    auth_store.mark_login(user.id)
    response.set_cookie(
        COOKIE_NAME,
        token,
        max_age=int(SESSION_TTL.total_seconds()),
        httponly=True,
        samesite="lax",
        secure=_is_https(request),
        path="/",
    )
    return {"user": user.public()}


@router.post("/logout")
def logout(request: Request, response: Response) -> dict:
    token = request.cookies.get(COOKIE_NAME)
    if token:
        auth_store.delete_session(token)
    response.delete_cookie(COOKIE_NAME, path="/")
    return {"status": "ok"}


def current_user(request: Request) -> Optional[User]:
    token = request.cookies.get(COOKIE_NAME)
    return auth_store.user_for_token(token) if token else None


@router.get("/me")
def me(request: Request) -> dict:
    user = current_user(request)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Belum masuk.")
    return {"user": user.public()}


def _same_origin(request: Request) -> bool:
    origin = request.headers.get("origin")
    if not origin:
        return True
    host = request.headers.get("x-forwarded-host") or request.headers.get("host", "")
    return urlparse(origin).netloc == host


def require_roles(*roles: str) -> Callable[[Request], User]:
    """Dependensi FastAPI: pengguna harus masuk dengan salah satu peran ini."""

    def dependency(request: Request) -> User:
        user = current_user(request)
        if not user:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Silakan masuk sebagai HR.")
        if user.role not in roles:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Akun ini tidak punya akses.")
        if request.method not in ("GET", "HEAD", "OPTIONS") and not _same_origin(request):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Permintaan dari situs lain ditolak.")
        return user

    return dependency


# HR dan admin punya akses yang sama (breakdown 2.4); peran hanya label akun
require_hr = require_roles("hr", "admin")
HrUser = Depends(require_hr)
