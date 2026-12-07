"""Akun pelamar: daftar, masuk, dan melihat status lamaran sendiri.

Pelamar hanya melihat posisi dan tahap lamarannya. Skor, ringkasan, kelebihan, dan
kekurangan adalah bahan HR dan tidak pernah dikirim ke pelamar.
"""

from __future__ import annotations

import threading
import time
from typing import Dict, List, Optional

from fastapi import APIRouter, HTTPException, Request, Response, status
from pydantic import BaseModel, Field

from src.applicants.store import SESSION_TTL, Applicant, applicant_store, email_key
from src.auth.passwords import DUMMY_HASH, hash_password, verify_password
from src.auth.routes import _is_https, _same_origin

COOKIE_NAME = "cs_applicant"
MAX_FAILURES = 5
FAILURE_WINDOW_SECONDS = 15 * 60

router = APIRouter(prefix="/api/v1/applicant", tags=["Akun Pelamar"])

_failures: Dict[str, List[float]] = {}
_failures_lock = threading.Lock()

# Bahasa untuk pelamar; tahap diubah manual oleh HR (Rule Bagian 6)
STAGE_LABELS = {
    "Seleksi": "Lamaran sedang diseleksi",
    "Asesmen": "Tahap asesmen",
    "Interview": "Tahap wawancara",
    "SPK": "Tahap penawaran kerja",
    "Ditolak": "Tidak dilanjutkan",
}


# Syarat sandi pelamar; sama dengan checklist di form daftar (ApplicantAuthForm)
APPLICANT_MIN_PASSWORD_LENGTH = 8


def password_problems(password: str) -> List[str]:
    problems = []
    if len(password) < APPLICANT_MIN_PASSWORD_LENGTH:
        problems.append(f"minimal {APPLICANT_MIN_PASSWORD_LENGTH} karakter")
    if not (any(c.islower() for c in password) and any(c.isupper() for c in password)):
        problems.append("ada huruf besar dan huruf kecil")
    if not any(c.isdigit() for c in password):
        problems.append("ada angka")
    return problems


# Teks persetujuan ada di frontend (utils/consent.ts). Bila teksnya diubah, naikkan versinya
# di kedua tempat; akun menyimpan versi yang disetujui beserta waktunya.
CONSENT_VERSION = "2026-11-20.1"


class RegisterRequest(BaseModel):
    consent: bool = False
    consent_version: str = Field(default="", max_length=40)
    full_name: str = Field(..., min_length=1, max_length=120)
    email: str = Field(..., min_length=3, max_length=200, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(..., min_length=1, max_length=200)


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=1, max_length=200)
    password: str = Field(..., min_length=1, max_length=200)


def _recent_failures(key: str) -> List[float]:
    cutoff = time.monotonic() - FAILURE_WINDOW_SECONDS
    with _failures_lock:
        _failures[key] = [t for t in _failures.get(key, []) if t > cutoff]
        return _failures[key]


def _set_session(request: Request, response: Response, applicant: Applicant) -> None:
    response.set_cookie(
        COOKIE_NAME,
        applicant_store.create_session(applicant.id),
        max_age=int(SESSION_TTL.total_seconds()),
        httponly=True,
        samesite="lax",
        secure=_is_https(request),
        path="/",
    )


MAX_CV_BYTES = 10 * 1024 * 1024
CV_TYPES = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}


def cv_content_type(filename: str, content: bytes) -> str:
    name = (filename or "").lower()
    for ext, ctype in CV_TYPES.items():
        if name.endswith(ext):
            return ctype
    return "application/pdf" if content[:5] == b"%PDF-" else "application/octet-stream"


def cv_download_response(stored: tuple, inline: bool = False) -> Response:
    """Berkas CV sebagai unduhan; nama berkas dikodekan agar aman di header.

    `inline` membuka CV di browser (tombol "Lihat CV"). Hanya PDF yang boleh tampil
    langsung, dan dikurung CSP sandbox; DOCX tetap diunduh karena browser tidak
    bisa menampilkannya.
    """
    from urllib.parse import quote

    filename, content_type, content = stored
    safe = quote(filename or "cv", safe="")
    show_inline = inline and content_type == "application/pdf"
    headers = {
        "Content-Disposition": f"{'inline' if show_inline else 'attachment'}; filename*=UTF-8''{safe}",
        "X-Content-Type-Options": "nosniff",
        "Cache-Control": "private, no-store",
    }
    if show_inline:
        headers["Content-Security-Policy"] = "sandbox"
    return Response(content=content, media_type=content_type, headers=headers)


def current_applicant(request: Request) -> Optional[Applicant]:
    token = request.cookies.get(COOKIE_NAME)
    return applicant_store.applicant_for_token(token) if token else None


def require_applicant(request: Request) -> Applicant:
    """Dependensi FastAPI: melamar (baca CV dan kirim formulir) wajib masuk akun pelamar."""
    applicant = current_applicant(request)
    if not applicant:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Silakan masuk atau buat akun pelamar dulu."
        )
    _require_same_origin(request)
    return applicant


def _require_same_origin(request: Request) -> None:
    if not _same_origin(request):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Permintaan dari situs lain ditolak.")


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(req: RegisterRequest, request: Request, response: Response) -> dict:
    _require_same_origin(request)
    if not req.consent:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Centang persetujuan pemrosesan data untuk membuat akun.",
        )
    if req.consent_version != CONSENT_VERSION:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Teks persetujuan sudah diperbarui. Muat ulang halaman, baca, lalu centang lagi.",
        )
    if not req.full_name.strip():
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Nama lengkap wajib diisi.")
    problems = password_problems(req.password)
    if problems:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Kata sandi belum memenuhi syarat: " + ", ".join(problems) + ".",
        )
    try:
        applicant = applicant_store.create(
            email_key(req.email), req.full_name.strip(), hash_password(req.password), CONSENT_VERSION
        )
    except ValueError:
        # Pesan sengaja tidak memastikan apakah email itu sudah punya akun
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Akun tidak bisa dibuat dengan email ini. Bila sudah pernah mendaftar, silakan masuk.",
        )
    _set_session(request, response, applicant)
    return {"applicant": applicant.public()}


@router.post("/login")
def login(req: LoginRequest, request: Request, response: Response) -> dict:
    _require_same_origin(request)
    key = email_key(req.email)
    throttle = f"{key}|{request.client.host if request.client else '?'}"
    if len(_recent_failures(throttle)) >= MAX_FAILURES:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Terlalu banyak percobaan masuk. Coba lagi dalam 15 menit.",
        )
    applicant = applicant_store.get_by_key(key)
    if not verify_password(req.password, applicant.password_hash if applicant else DUMMY_HASH) or not applicant:
        with _failures_lock:
            _failures.setdefault(throttle, []).append(time.monotonic())
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Email atau kata sandi salah.")
    with _failures_lock:
        _failures.pop(throttle, None)
    _set_session(request, response, applicant)
    return {"applicant": applicant.public()}


@router.post("/logout")
def logout(request: Request, response: Response) -> dict:
    token = request.cookies.get(COOKIE_NAME)
    if token:
        applicant_store.delete_session(token)
    response.delete_cookie(COOKIE_NAME, path="/")
    return {"status": "ok"}


@router.get("/me")
def me(request: Request) -> dict:
    applicant = current_applicant(request)
    if not applicant:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Belum masuk.")
    return {"applicant": applicant.public()}


@router.get("/applications")
def my_applications(request: Request) -> List[dict]:
    from src.storage.repository import dossier_repo, vacancy_repo

    applicant = current_applicant(request)
    if not applicant:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Silakan masuk dulu.")
    items = []
    for application_id in applicant_store.application_ids(applicant.id):
        dossier = dossier_repo.get_dossier(application_id)
        if not dossier:
            continue
        applied_id = dossier.applied_vacancy_id or dossier.vacancy_id
        vacancy = vacancy_repo.get_by_id(applied_id)
        stage = dossier.evaluation_stage.value
        items.append(
            {
                "application_id": application_id,
                "position_title": vacancy.position_title if vacancy else applied_id,
                "stage": stage,
                "status_label": STAGE_LABELS.get(stage, stage),
            }
        )
    return items


def _own_application(request: Request, application_id: str) -> Applicant:
    applicant = current_applicant(request)
    if not applicant:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Silakan masuk dulu.")
    if application_id not in applicant_store.application_ids(applicant.id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lamaran tidak ditemukan.")
    return applicant


@router.get("/applications/{application_id}/form")
def my_application_form(application_id: str, request: Request) -> dict:
    """Formulir lamaran milik pelamar sendiri, hanya baca. Tidak memuat skor atau penilaian."""
    from src.storage.repository import dossier_repo

    _own_application(request, application_id)
    submission = dossier_repo.get_submission(application_id)
    if not submission:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Formulir lamaran tidak ditemukan.")
    pii = dossier_repo.get_quarantined_pii(application_id)
    contact = (
        {
            "full_name": pii.full_name,
            "phone_number": pii.phone_number,
            "email_address": pii.email_address,
            "social_media_links": pii.social_media_links or [],
        }
        if pii
        else None
    )
    view = submission.model_dump(mode="json")
    view["contact"] = contact
    view["cv"] = dossier_repo.get_cv_info(application_id)
    return view


@router.get("/applications/{application_id}/cv")
def my_application_cv(application_id: str, request: Request, inline: bool = False) -> Response:
    from src.storage.repository import dossier_repo

    _own_application(request, application_id)
    stored = dossier_repo.get_cv(application_id)
    if not stored:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="CV tidak tersimpan untuk lamaran ini.")
    return cv_download_response(stored, inline)
