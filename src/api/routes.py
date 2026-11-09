"""
TIG Recruitment Screening - FastAPI Web Router & Endpoints
Kode Referensi RFC: SPEC-TIG-2026-RECRUIT-01
Doktrin: Form-First, Anti-Bias PII Isolation, Deterministic 4-Dimension Scoring, Zero Knockout
"""

from __future__ import annotations
import uuid
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, File, HTTPException, Query, UploadFile, status
from pydantic import BaseModel, Field

from src.domain.schemas import (
    CandidateScoreDossier,
    JobPositionRequirement,
    MultiPositionProgramDossier,
    QuarantinedPersonalInfo,
    HRContactInfo,
    VisualScoreBand,
)
from src.domain.evaluator import (
    evaluate_candidate,
    evaluate_multi_position,
)
from src.ingestion.extractor import (
    extract_text_from_file,
    parse_cv_text_to_draft_form,
)
from src.ingestion.sanitizer import (
    sanitize_and_isolate_pii,
)
from src.storage.repository import (
    dossier_repo,
    vacancy_repo,
)

router = APIRouter(prefix="/api/v1", tags=["Recruitment Screening Engine"])


# ============================================================================
# REQUEST & RESPONSE MODELS
# ============================================================================

class ExtractTextPayload(BaseModel):
    raw_text: str = Field(..., min_length=10, description="Teks mentah CV pelamar")
    application_id: Optional[str] = None
    vacancy_id: Optional[str] = "VAC-BE-01"


class MultiPositionSubmissionRequest(BaseModel):
    candidate_form: Dict[str, Any] = Field(..., description="Data form digital kandidat")
    position_ids: List[str] = Field(..., min_length=2, description="Daftar ID lowongan pilihan kandidat (prioritas 1 & 2)")
    evaluate_all_ai: bool = Field(default=False, description="True jika opsi kedua juga dievaluasi AI penuh, False untuk fallback 85%")


# ============================================================================
# 1. PARADIGMA FORM-FIRST: EKSTRAKSI DOKUMEN MENJADI DRAF FORMULIR
# ============================================================================

@router.post(
    "/extract-draft",
    summary="Ekstraksi CV (PDF/Word) menjadi Draf Formulir Digital",
    description="Membaca berkas CV dan mengisi formulir otomatis untuk ditinjau dan diperbaiki oleh kandidat sebelum disubmit."
)
async def extract_cv_to_draft_form(
    file: UploadFile = File(...),
    vacancy_id: str = Query(default="VAC-BE-01", description="ID lowongan tujuan")
) -> Dict[str, Any]:
    # Validasi eksistensi lowongan
    vac = vacancy_repo.get_by_id(vacancy_id)
    if not vac:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Lowongan dengan ID '{vacancy_id}' tidak ditemukan."
        )

    content = await file.read()
    if not content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Berkas dokumen kosong."
        )

    try:
        extracted_text = extract_text_from_file(content, filename=file.filename or "cv.pdf")
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Gagal mengekstrak teks dari berkas: {str(exc)}"
        )

    app_id = f"APP-{uuid.uuid4().hex[:8].upper()}"
    draft_form = parse_cv_text_to_draft_form(
        cv_text=extracted_text,
        application_id=app_id,
        vacancy_id=vacancy_id,
    )

    return {
        "status": "success",
        "message": "Dokumen CV berhasil diekstrak ke draf formulir digital. Silakan review dan perbaiki sebelum konfirmasi submit.",
        "draft_form": draft_form
    }


@router.post(
    "/extract-draft-text",
    summary="Ekstraksi Teks Mentah CV menjadi Draf Formulir Digital"
)
def extract_raw_text_to_draft_form(payload: ExtractTextPayload) -> Dict[str, Any]:
    app_id = payload.application_id or f"APP-{uuid.uuid4().hex[:8].upper()}"
    vac_id = payload.vacancy_id or "VAC-BE-01"

    draft_form = parse_cv_text_to_draft_form(
        cv_text=payload.raw_text,
        application_id=app_id,
        vacancy_id=vac_id,
    )

    return {
        "status": "success",
        "message": "Teks CV berhasil dikonversi ke draf formulir.",
        "draft_form": draft_form
    }


# ============================================================================
# 2. SUBMIT FORMULIR TERSTRUKTUR & PENILAIAN 4-DIMENSI DETERMINISTIK
# ============================================================================

@router.post(
    "/candidates/submit",
    response_model=CandidateScoreDossier,
    summary="Konfirmasi Formulir & Evaluasi Kualifikasi Kandidat (Single Position)",
    description="Mengkarantina PII ke brankas rahasia dan mengevaluasi data form murni terhadap 4 dimensi rubrik."
)
def submit_and_evaluate_candidate(
    form_payload: Dict[str, Any]
) -> CandidateScoreDossier:
    # 1. Karantina Data Pribadi Sensitif (Anti-Bias Quarantine Gate)
    try:
        quarantined_pii, clean_submission = sanitize_and_isolate_pii(form_payload)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Format formulir kandidat tidak valid: {str(exc)}"
        )

    # Simpan PII ke brankas repositori tertutup
    dossier_repo.save_quarantined_pii(quarantined_pii)

    # 2. Ambil Persyaratan Posisi
    vac = vacancy_repo.get_by_id(clean_submission.vacancy_id)
    if not vac:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Lowongan kerja '{clean_submission.vacancy_id}' tidak ditemukan."
        )

    # 3. Eksekusi Penilaian Deterministik 4-Dimensi
    dossier = evaluate_candidate(clean_submission, vac)

    # Simpan hasil penilaian dossier
    dossier_repo.save_dossier(dossier)

    return dossier


@router.post(
    "/candidates/submit-multi",
    response_model=MultiPositionProgramDossier,
    summary="Konfirmasi Formulir & Evaluasi Multi-Posisi Program",
    description="Mengevaluasi pelamar lowongan program dengan opsi prioritas 1 & 2 serta fallback 85% jika opsi 2 tidak dinilai AI."
)
def submit_and_evaluate_multi_position(
    req: MultiPositionSubmissionRequest
) -> MultiPositionProgramDossier:
    # 1. Karantina PII
    try:
        quarantined_pii, clean_submission = sanitize_and_isolate_pii(req.candidate_form)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Format formulir kandidat tidak valid: {str(exc)}"
        )

    dossier_repo.save_quarantined_pii(quarantined_pii)

    # 2. Ambil Persyaratan Semua Posisi Terpilih
    positions: List[JobPositionRequirement] = []
    for pid in req.position_ids:
        pos = vacancy_repo.get_by_id(pid)
        if not pos:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Lowongan program '{pid}' tidak ditemukan."
            )
        positions.append(pos)

    # Tentukan apakah opsi kedua menggunakan fallback 85%
    unprocessed_set = set()
    if not req.evaluate_all_ai and len(positions) > 1:
        # Posisi kedua dan seterusnya ditandai unprocessed untuk memicu fallback 85%
        for p in positions[1:]:
            unprocessed_set.add(p.vacancy_id)

    # 3. Evaluasi Multi-Posisi
    multi_dossier = evaluate_multi_position(
        submission=clean_submission,
        positions=positions,
        unprocessed_position_ids=unprocessed_set
    )

    dossier_repo.save_multi_dossier(multi_dossier)
    return multi_dossier


# ============================================================================
# 3. LOWONGAN & TELEMETRI EVALUASI
# ============================================================================

@router.get(
    "/vacancies",
    response_model=List[JobPositionRequirement],
    summary="Daftar Semua Lowongan Pekerjaan Aktif"
)
def list_vacancies() -> List[JobPositionRequirement]:
    return vacancy_repo.list_all()


@router.get(
    "/vacancies/{vacancy_id}",
    response_model=JobPositionRequirement,
    summary="Detail Persyaratan Lowongan Pekerjaan"
)
def get_vacancy(vacancy_id: str) -> JobPositionRequirement:
    vac = vacancy_repo.get_by_id(vacancy_id)
    if not vac:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lowongan tidak ditemukan.")
    return vac


@router.get(
    "/dossiers",
    response_model=List[CandidateScoreDossier],
    summary="Daftar Dossier Hasil Evaluasi (HR Leaderboard)",
    description="Menampilkan leaderboard hasil evaluasi kandidat dengan sorting skor tertinggi dan filter visual band."
)
def list_dossiers(
    vacancy_id: Optional[str] = Query(None, description="Filter berdasarkan ID lowongan"),
    visual_band: Optional[VisualScoreBand] = Query(None, description="Filter berdasarkan band (Tinggi, Sedang, Rendah)"),
    min_score: Optional[int] = Query(None, ge=0, le=100, description="Ambang skor minimum")
) -> List[CandidateScoreDossier]:
    dossiers = dossier_repo.list_all_dossiers()

    if vacancy_id:
        dossiers = [d for d in dossiers if d.vacancy_id == vacancy_id]
    if visual_band:
        dossiers = [d for d in dossiers if d.visual_band == visual_band]
    if min_score is not None:
        dossiers = [d for d in dossiers if d.final_score >= min_score]

    return dossiers


@router.get(
    "/dossiers/{candidate_id}",
    response_model=CandidateScoreDossier,
    summary="Detail Dossier Skor Penilaian Kandidat"
)
def get_dossier_detail(candidate_id: str) -> CandidateScoreDossier:
    dossier = dossier_repo.get_dossier(candidate_id)
    if not dossier:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dossier kandidat tidak ditemukan.")
    return dossier


@router.get(
    "/hr/contact/{candidate_id}",
    response_model=HRContactInfo,
    summary="Akses Khusus HR: Ambil Informasi Kontak Resmi Pelamar",
    description="Endpoint terproteksi untuk mengambil nomor telepon dan email pelamar setelah proses ranking AI selesai. Atribut demografis sensitif (gender, agama, tanggal lahir) tidak disertakan (UU PDP & Anti-Bias)."
)
def get_candidate_contact_info(candidate_id: str) -> HRContactInfo:
    pii = dossier_repo.get_quarantined_pii(candidate_id)
    if not pii:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Data kontak kandidat tidak ditemukan.")
    return HRContactInfo(
        candidate_id=pii.candidate_id,
        full_name=pii.full_name,
        phone_number=pii.phone_number,
        email_address=pii.email_address,
        social_media_links=pii.social_media_links or [],
    )
