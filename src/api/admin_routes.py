"""
Menu kelola lowongan (Rule Screening Bagian 2-4).

HR mengatur persyaratan per posisi, bobot empat kriteria (total wajib 100%),
daftar kampus per tier ("Target Pendidikan"), opsi posisi program, dan daftar
kampus. Peran admin sudah digabung ke HR (keputusan pemilik produk,
18 November 2026; breakdown 2.4). Path /api/v1/admin tetap dipakai.
"""

from __future__ import annotations

import re
import uuid
from typing import List, Optional

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from pydantic import BaseModel, Field

from src.api.routes import reassess
from src.auth.routes import require_hr
from src.auth.store import User
from src.domain.schemas import CandidateScoreDossier, JobPositionRequirement
from src.storage.campuses import Campus, campus_store, parse_campus_csv
from src.storage.repository import dossier_repo, vacancy_repo

router = APIRouter(prefix="/api/v1/admin", tags=["Kelola Lowongan"])

# Rule Bagian 5 dan audit R-11: persyaratan tidak boleh memasukkan kembali data
# yang dilarang dipakai menilai. Ini peringatan, bukan penolakan.
BIAS_PATTERNS = [
    (r"\b(?:usia|umur|maks(?:imal|\.)?\s*\d{2}\s*tahun|\d{2}\s*tahun\s*ke\s*bawah|age|years?\s*old)\b", "usia"),
    (r"\b(?:pria|wanita|laki-laki|perempuan|gender|jenis\s+kelamin|male|female)\b", "jenis kelamin"),
    (r"\b(?:agama|muslim|muslimah|kristen|katolik|hindu|buddha|konghucu|berhijab|religion)\b", "agama"),
    (r"\b(?:menikah|belum\s+menikah|lajang|single|married|status\s+pernikahan)\b", "status pernikahan"),
    (r"\b(?:berpenampilan|penampilan\s+menarik|good\s+looking|tinggi\s+badan|berat\s+badan)\b", "penampilan"),
]


class VacancyInput(JobPositionRequirement):
    """Isian lowongan dari HR. vacancy_id dibuat sistem bila kosong."""

    vacancy_id: str = ""
    sort_order: Optional[int] = Field(default=None, description="Urutan tampil; juga urutan opsi program")


class VacancyAdminView(BaseModel):
    vacancy: JobPositionRequirement
    sort_order: Optional[int]
    application_count: int
    stale_count: int


class SaveResult(BaseModel):
    vacancy: JobPositionRequirement
    warnings: List[str]
    marked_stale: int


class ReassessAllResult(BaseModel):
    reassessed: int


def bias_warnings(vacancy: JobPositionRequirement) -> List[str]:
    texts = [vacancy.position_title, *vacancy.key_competencies, *vacancy.key_qualifications, *vacancy.experience_requirements]
    warnings = []
    for pattern, label in BIAS_PATTERNS:
        hits = sorted({t for t in texts if re.search(pattern, t, re.IGNORECASE)})
        if hits:
            warnings.append(
                f"Persyaratan menyebut {label} ({'; '.join(hits)}). Rule Screening Bagian 5 melarang data ini "
                "dipakai dalam penilaian; sebaiknya dihapus."
            )
    return warnings


def _dossiers_for(vacancy_id: str) -> List[CandidateScoreDossier]:
    return [
        d
        for d in dossier_repo.list_all_dossiers()
        if d.vacancy_id == vacancy_id or any(o.vacancy_id == vacancy_id for o in d.program_options)
    ]


def _to_requirement(payload: VacancyInput, vacancy_id: str) -> JobPositionRequirement:
    data = payload.model_dump(exclude={"sort_order", "is_archived"})
    data["vacancy_id"] = vacancy_id
    if not data.get("is_program_vacancy"):
        data["program_id"] = None
    elif not (data.get("program_id") or "").strip():
        raise HTTPException(status_code=422, detail="Lowongan program wajib punya ID program.")
    return JobPositionRequirement.model_validate(data)


@router.get("/vacancies", response_model=List[VacancyAdminView])
def admin_list_vacancies(user: User = Depends(require_hr)) -> List[VacancyAdminView]:
    dossiers = dossier_repo.list_all_dossiers()
    views = []
    for vacancy in vacancy_repo.list_all():
        mine = [
            d for d in dossiers
            if d.vacancy_id == vacancy.vacancy_id or any(o.vacancy_id == vacancy.vacancy_id for o in d.program_options)
        ]
        views.append(
            VacancyAdminView(
                vacancy=vacancy,
                sort_order=vacancy_repo.sort_order(vacancy.vacancy_id),
                application_count=len(mine),
                stale_count=sum(1 for d in mine if d.is_stale),
            )
        )
    return views


@router.post("/vacancies", response_model=SaveResult, status_code=status.HTTP_201_CREATED)
def admin_create_vacancy(payload: VacancyInput, user: User = Depends(require_hr)) -> SaveResult:
    vacancy_id = payload.vacancy_id.strip() or f"VAC-{uuid.uuid4().hex[:6].upper()}"
    if not re.fullmatch(r"[A-Za-z0-9_-]{3,40}", vacancy_id):
        raise HTTPException(status_code=422, detail="ID lowongan hanya boleh huruf, angka, '-' atau '_' (3-40 karakter).")
    if vacancy_repo.get_by_id(vacancy_id):
        raise HTTPException(status_code=409, detail=f"ID lowongan '{vacancy_id}' sudah dipakai.")
    vacancy = _to_requirement(payload, vacancy_id)  # lowongan baru tidak pernah langsung diarsipkan
    vacancy_repo.save(vacancy, sort_order=payload.sort_order)
    return SaveResult(vacancy=vacancy, warnings=bias_warnings(vacancy), marked_stale=0)


@router.put("/vacancies/{vacancy_id}", response_model=SaveResult)
def admin_update_vacancy(vacancy_id: str, payload: VacancyInput, user: User = Depends(require_hr)) -> SaveResult:
    current = vacancy_repo.get_by_id(vacancy_id)
    if not current:
        raise HTTPException(status_code=404, detail="Lowongan tidak ditemukan.")
    if current.is_archived:
        raise HTTPException(status_code=409, detail="Lowongan ini diarsipkan. Pulihkan dulu sebelum mengubahnya.")
    vacancy = _to_requirement(payload, vacancy_id)
    vacancy_repo.save(vacancy, sort_order=payload.sort_order)

    changed = current.model_dump(exclude={"is_open"}) != vacancy.model_dump(exclude={"is_open"})
    marked = _mark_stale(vacancy_id) if changed else 0
    return SaveResult(vacancy=vacancy, warnings=bias_warnings(vacancy), marked_stale=marked)


def _mark_stale(vacancy_id: str) -> int:
    """Persyaratan berubah: skor yang ada dihitung dengan persyaratan lama, jadi ditandai usang sampai dinilai ulang."""
    marked = 0
    for dossier in _dossiers_for(vacancy_id):
        if dossier.final_score is not None and not dossier.is_stale:
            dossier_repo.save_dossier(dossier.model_copy(update={"is_stale": True}))
            marked += 1
    return marked


class ArchiveRequest(BaseModel):
    archived: bool = Field(..., description="True = arsipkan, False = pulihkan dari arsip")


class DeleteResult(BaseModel):
    vacancy_id: str
    applications_deleted: int


@router.post("/vacancies/{vacancy_id}/archive", response_model=JobPositionRequirement)
def admin_archive_vacancy(vacancy_id: str, payload: ArchiveRequest, user: User = Depends(require_hr)) -> JobPositionRequirement:
    """Arsip: lowongan ditutup dan disembunyikan dari daftar utama; data kandidat tetap tersimpan. Pulihkan membatalkannya (lowongan tetap tertutup)."""
    current = vacancy_repo.get_by_id(vacancy_id)
    if not current:
        raise HTTPException(status_code=404, detail="Lowongan tidak ditemukan.")
    update = {"is_archived": payload.archived}
    if payload.archived:
        update["is_open"] = False
    vacancy = current.model_copy(update=update)
    vacancy_repo.save(vacancy)
    return vacancy


@router.delete("/vacancies/{vacancy_id}", response_model=DeleteResult)
def admin_delete_vacancy(vacancy_id: str, confirm_title: str, user: User = Depends(require_hr)) -> DeleteResult:
    """Hapus permanen lowongan beserta semua lamaran, CV, dan penilaiannya. Wajib menuliskan nama lowongan persis."""
    current = vacancy_repo.get_by_id(vacancy_id)
    if not current:
        raise HTTPException(status_code=404, detail="Lowongan tidak ditemukan.")
    if confirm_title.strip() != current.position_title.strip():
        raise HTTPException(status_code=422, detail="Nama lowongan yang diketik tidak sama. Penghapusan dibatalkan.")
    if current.is_program_vacancy and _dossiers_for(vacancy_id):
        raise HTTPException(
            status_code=409,
            detail="Lowongan program yang sudah punya lamaran tidak bisa dihapus. Arsipkan saja.",
        )
    deleted = dossier_repo.delete_for_vacancy(vacancy_id)
    vacancy_repo.delete(vacancy_id)
    return DeleteResult(vacancy_id=vacancy_id, applications_deleted=deleted)


@router.post("/vacancies/{vacancy_id}/reassess-all", response_model=ReassessAllResult)
def admin_reassess_all(
    vacancy_id: str, background_tasks: BackgroundTasks, user: User = Depends(require_hr)
) -> ReassessAllResult:
    if not vacancy_repo.get_by_id(vacancy_id):
        raise HTTPException(status_code=404, detail="Lowongan tidak ditemukan.")
    count = 0
    for dossier in _dossiers_for(vacancy_id):
        if dossier_repo.get_submission(dossier.application_id):
            reassess(dossier.application_id, background_tasks)
            count += 1
    return ReassessAllResult(reassessed=count)




# Master daftar kampus


class CampusImport(BaseModel):
    csv: str = Field(..., min_length=1, max_length=2_000_000, description="kode_pt,nama,singkatan;singkatan")


@router.get("/campuses", response_model=List[Campus])
def admin_list_campuses(user: User = Depends(require_hr)) -> List[Campus]:
    return campus_store.list_all()


@router.post("/campuses", response_model=Campus, status_code=status.HTTP_201_CREATED)
def admin_add_campus(campus: Campus, user: User = Depends(require_hr)) -> Campus:
    try:
        return campus_store.add(campus)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc))


@router.put("/campuses/{campus_id}", response_model=Campus)
def admin_update_campus(campus_id: int, campus: Campus, user: User = Depends(require_hr)) -> Campus:
    try:
        updated = campus_store.update(campus_id, campus)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    if not updated:
        raise HTTPException(status_code=404, detail="Kampus tidak ditemukan.")
    return updated


@router.post("/campuses/import")
def admin_import_campuses(payload: CampusImport, user: User = Depends(require_hr)) -> dict:
    try:
        campuses = parse_campus_csv(payload.csv)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    return campus_store.import_many(campuses)
