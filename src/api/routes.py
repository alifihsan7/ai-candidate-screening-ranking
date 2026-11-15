"""
TIG Recruitment Screening - FastAPI Web Router & Endpoints
Kode Referensi RFC: SPEC-TIG-2026-RECRUIT-01
Doktrin: Form-First, Anti-Bias PII Isolation, Deterministic 4-Dimension Scoring, Zero Knockout
"""

from __future__ import annotations
import logging
import os
import uuid
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, Query, UploadFile, status
from pydantic import BaseModel, Field

from src.domain.schemas import (
    CandidateFormSubmission,
    CandidateScoreDossier,
    JobPositionRequirement,
    HRContactInfo,
    RecruitmentStage,
    VisualScoreBand,
)
from src.domain.evaluator import evaluate_candidate
from src.screening.jev_client import JevAssessor, JevClient
from src.screening.rule_engine import (
    assess_program,
    assess_single,
    pending_dossier,
    resolve_program,
)
import asyncio

from src.ingestion.document_reader import read_document
from src.ingestion.extractor import (
    UNREADABLE_CV_MESSAGE,
    has_readable_text,
    parse_cv_text_to_draft_form,
)
from src.ingestion.jev_checks import check_draft_with_jev
from src.ingestion.sanitizer import (
    sanitize_and_isolate_pii,
)
from src.auth.routes import require_hr
from src.auth.store import User, auth_store
from src.storage.campuses import campus_store
from src.storage.repository import (
    assessment_store,
    dossier_repo,
    vacancy_repo,
)

router = APIRouter(prefix="/api/v1", tags=["Recruitment Screening Engine"])
logger = logging.getLogger(__name__)

# Rule Screening: penilaian dilakukan model AI (Jev). Mesin "legacy" adalah
# pencocokan teks deterministik lama dan hanya dipakai selama Jev belum
# diaktifkan (keputusan K-06 soal pengiriman data ke TypeSafe).
SCORING_ENGINE_ENV = "SCORING_ENGINE"


def scoring_engine() -> str:
    return "jev" if os.environ.get(SCORING_ENGINE_ENV, "").strip().lower() == "jev" else "legacy"


_assessment_store = assessment_store
_assessor: Optional[JevAssessor] = None
_jev_client: Optional[JevClient] = None


def get_jev_client() -> JevClient:
    global _jev_client
    if _jev_client is None:
        _jev_client = JevClient.from_env()
    return _jev_client


def get_assessor() -> JevAssessor:
    global _assessor
    if _assessor is None:
        _assessor = JevAssessor(get_jev_client(), _assessment_store)
    return _assessor


async def _finish_draft(draft: Dict[str, Any], *, used_ocr: bool) -> Dict[str, Any]:
    """Pengecekan Jev (bila aktif), catatan untuk kandidat, lalu buang kolom internal."""
    if scoring_engine() == "jev" and (draft.get("experiences") or draft.get("_education_sources")):
        try:
            await check_draft_with_jev(draft, get_assessor()._client)
        except Exception:  # noqa: BLE001 - draf tetap dipakai tanpa pengecekan Jev
            logger.exception("Pengecekan Jev draf CV gagal")
    notes = draft.setdefault("autofill_notes", [])
    if used_ocr:
        notes.insert(
            0,
            "CV ini berupa gambar dan dibaca dengan OCR. Periksa ejaan nama, angka, dan tanggal.",
        )
    draft.pop("_education_sources", None)
    return draft


# ============================================================================
# REQUEST & RESPONSE MODELS
# ============================================================================

class ExtractTextPayload(BaseModel):
    raw_text: str = Field(..., min_length=10, description="Teks mentah CV pelamar")
    application_id: Optional[str] = None
    vacancy_id: Optional[str] = "VAC-BE-01"


class MultiPositionSubmissionRequest(BaseModel):
    candidate_form: Dict[str, Any] = Field(..., description="Data form digital kandidat")
    priority_ids: List[str] = Field(
        default_factory=list,
        max_length=2,
        description="Urutan prioritas pilihan kandidat (opsional). Kosong = sistem menetapkan 2 skor tertinggi.",
    )


class StageUpdateRequest(BaseModel):
    stage: RecruitmentStage
    note: Optional[str] = Field(default=None, max_length=500)


def _program_options(vacancy: JobPositionRequirement) -> List[JobPositionRequirement]:
    """Opsi posisi program yang masih dibuka, dalam urutan konfigurasi."""
    if vacancy.program_id:
        options = [o for o in vacancy_repo.list_program_options(vacancy.program_id) if o.is_open]
        if options:
            return options
    return [vacancy]


def _keep_stage(new: CandidateScoreDossier, application_id: str) -> CandidateScoreDossier:
    """Status rekrutmen hanya diubah HR; penilaian (ulang) tidak boleh mengubahnya."""
    previous = dossier_repo.get_dossier(application_id)
    if previous is None:
        return new
    return new.model_copy(update={"evaluation_stage": previous.evaluation_stage})


def _legacy_program_dossier(
    submission: CandidateFormSubmission,
    options: List[JobPositionRequirement],
    priority_ids: List[str],
) -> CandidateScoreDossier:
    per_option = {opt.vacancy_id: evaluate_candidate(submission, opt) for opt in options}
    scored = {
        vid: (d.final_score, f"Dinilai mesin legacy: {d.visual_band.value}.")
        for vid, d in per_option.items()
        if d.final_score is not None
    }
    primary_id, ranked = resolve_program(options, scored, priority_ids)
    base = per_option[primary_id]
    return base.model_copy(
        update={"sub_scores": None, "program_options": ranked, "resolved_campus_tier": base.resolved_campus_tier}
    )


async def _run_jev_single(submission: CandidateFormSubmission, vacancy: JobPositionRequirement, force: bool) -> None:
    try:
        dossier = await assess_single(get_assessor(), submission, vacancy, force=force)
    except Exception:  # noqa: BLE001 - lamaran tetap "Belum dinilai"
        logger.exception("Penilaian Jev gagal untuk %s", submission.application_id)
        return
    dossier_repo.save_dossier(_keep_stage(dossier, submission.application_id))


async def _run_jev_program(
    submission: CandidateFormSubmission,
    options: List[JobPositionRequirement],
    priority_ids: List[str],
    applied_vacancy_id: str,
    force: bool,
) -> None:
    try:
        dossier = await assess_program(
            get_assessor(),
            submission,
            options,
            priority_ids=priority_ids,
            applied_vacancy_id=applied_vacancy_id,
            force=force,
        )
    except Exception:  # noqa: BLE001 - lamaran tetap "Belum dinilai"
        logger.exception("Penilaian Jev program gagal untuk %s", submission.application_id)
        return
    dossier_repo.save_dossier(_keep_stage(dossier, submission.application_id))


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
        # Docling/OCR berat di CPU; jalankan di thread agar permintaan lain tidak tertahan
        result = await asyncio.to_thread(read_document, content, file.filename or "cv.pdf")
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))
    except Exception:
        logger.exception("Gagal membaca berkas CV")
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Berkas CV tidak dapat dibaca. Pastikan berkas PDF atau DOCX tidak rusak, atau isi formulir secara manual.",
        )

    if not has_readable_text(result.text):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=UNREADABLE_CV_MESSAGE)

    app_id = f"APP-{uuid.uuid4().hex[:8].upper()}"
    draft_form = parse_cv_text_to_draft_form(
        cv_text=result.text,
        application_id=app_id,
        vacancy_id=vacancy_id,
    )
    draft_form = await _finish_draft(draft_form, used_ocr=result.used_ocr)

    return {
        "status": "success",
        "message": "Dokumen CV berhasil diekstrak ke draf formulir digital. Silakan review dan perbaiki sebelum konfirmasi submit.",
        "draft_form": draft_form
    }


@router.post(
    "/extract-draft-text",
    summary="Ekstraksi Teks Mentah CV menjadi Draf Formulir Digital"
)
async def extract_raw_text_to_draft_form(payload: ExtractTextPayload) -> Dict[str, Any]:
    app_id = payload.application_id or f"APP-{uuid.uuid4().hex[:8].upper()}"
    vac_id = payload.vacancy_id or "VAC-BE-01"

    draft_form = parse_cv_text_to_draft_form(
        cv_text=payload.raw_text,
        application_id=app_id,
        vacancy_id=vac_id,
    )
    draft_form = await _finish_draft(draft_form, used_ocr=False)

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
    summary="Kirim formulir lamaran lowongan reguler",
    description=(
        "Memisahkan data pribadi lalu menilai formulir. Dengan SCORING_ENGINE=jev, penilaian berjalan"
        " di latar dan dossier berstatus 'Belum Dinilai' sampai Jev selesai."
    ),
)
def submit_and_evaluate_candidate(
    form_payload: Dict[str, Any],
    background_tasks: BackgroundTasks,
) -> CandidateScoreDossier:
    try:
        quarantined_pii, clean_submission = sanitize_and_isolate_pii(form_payload)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Format formulir kandidat tidak valid: {str(exc)}"
        )

    vac = vacancy_repo.get_by_id(clean_submission.vacancy_id)
    if not vac or not vac.is_open:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Lowongan kerja '{clean_submission.vacancy_id}' tidak ditemukan atau sudah ditutup."
        )

    dossier_repo.save_quarantined_pii(quarantined_pii)
    dossier_repo.save_submission(clean_submission)

    if scoring_engine() == "jev":
        dossier = pending_dossier(clean_submission.application_id, vac.vacancy_id)
        background_tasks.add_task(_run_jev_single, clean_submission, vac, False)
    else:
        dossier = evaluate_candidate(clean_submission, vac)

    dossier_repo.save_dossier(dossier)
    return dossier


@router.post(
    "/candidates/submit-multi",
    response_model=CandidateScoreDossier,
    summary="Kirim formulir lamaran lowongan program (multi-posisi)",
    description=(
        "Rule Bagian 7: kandidat dinilai terhadap semua opsi posisi program. Bila kandidat memilih urutan"
        " prioritas, skor utama = skor prioritas pertama; bila tidak, sistem menetapkan dua skor tertinggi."
        " Opsi yang tidak dinilai model AI mendapat 85% dari skor utama."
    ),
)
def submit_and_evaluate_multi_position(
    req: MultiPositionSubmissionRequest,
    background_tasks: BackgroundTasks,
) -> CandidateScoreDossier:
    try:
        quarantined_pii, clean_submission = sanitize_and_isolate_pii(req.candidate_form)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Format formulir kandidat tidak valid: {str(exc)}"
        )

    vac = vacancy_repo.get_by_id(clean_submission.vacancy_id)
    if not vac or not vac.is_program_vacancy or not vac.is_open:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Lowongan program '{clean_submission.vacancy_id}' tidak ditemukan."
        )
    options = _program_options(vac)
    option_ids = {o.vacancy_id for o in options}
    unknown = [pid for pid in req.priority_ids if pid not in option_ids]
    if unknown or len(set(req.priority_ids)) != len(req.priority_ids):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Pilihan prioritas tidak valid untuk program ini: {unknown or req.priority_ids}",
        )

    dossier_repo.save_quarantined_pii(quarantined_pii)
    dossier_repo.save_submission(clean_submission)

    if scoring_engine() == "jev":
        dossier = pending_dossier(clean_submission.application_id, vac.vacancy_id)
        background_tasks.add_task(
            _run_jev_program, clean_submission, options, list(req.priority_ids), vac.vacancy_id, False
        )
    else:
        dossier = _legacy_program_dossier(clean_submission, options, list(req.priority_ids))

    dossier_repo.save_dossier(dossier)
    return dossier


@router.post(
    "/dossiers/{candidate_id}/reassess",
    response_model=CandidateScoreDossier,
    summary="HR meminta penilaian ulang",
    description="Rule Bagian 1 poin 5. Catatan penilaian lama tetap tersimpan sebagai riwayat.",
)
def reassess_candidate(
    candidate_id: str,
    background_tasks: BackgroundTasks,
    user: User = Depends(require_hr),
) -> CandidateScoreDossier:
    return reassess(candidate_id, background_tasks)


def reassess(candidate_id: str, background_tasks: BackgroundTasks) -> CandidateScoreDossier:
    """Menilai ulang satu lamaran; dipakai HR (satu kandidat) dan admin (semua kandidat lowongan)."""
    current = dossier_repo.get_dossier(candidate_id)
    submission = dossier_repo.get_submission(candidate_id)
    if not current or not submission:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lamaran tidak ditemukan.")
    vac = vacancy_repo.get_by_id(submission.vacancy_id)
    if not vac:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lowongan tidak ditemukan.")

    if scoring_engine() == "jev":
        dossier = pending_dossier(candidate_id, current.vacancy_id).model_copy(
            update={"evaluation_stage": current.evaluation_stage}
        )
        if vac.is_program_vacancy:
            priority_ids = [
                o.vacancy_id for o in current.program_options if o.priority_level and not o.is_auto_priority
            ]
            background_tasks.add_task(
                _run_jev_program, submission, _program_options(vac), priority_ids, vac.vacancy_id, True
            )
        else:
            background_tasks.add_task(_run_jev_single, submission, vac, True)
    elif vac.is_program_vacancy:
        priority_ids = [o.vacancy_id for o in current.program_options if o.priority_level and not o.is_auto_priority]
        dossier = _keep_stage(_legacy_program_dossier(submission, _program_options(vac), priority_ids), candidate_id)
    else:
        dossier = _keep_stage(evaluate_candidate(submission, vac), candidate_id)

    dossier_repo.save_dossier(dossier)
    return dossier


@router.patch(
    "/dossiers/{candidate_id}/stage",
    response_model=CandidateScoreDossier,
    summary="HR mengubah status kandidat secara manual",
    description="Rule Bagian 6: Seleksi → Asesmen → Interview → SPK, atau Ditolak. Tidak ada perubahan otomatis.",
)
def update_candidate_stage(
    candidate_id: str,
    req: StageUpdateRequest,
    user: User = Depends(require_hr),
) -> CandidateScoreDossier:
    current = dossier_repo.get_dossier(candidate_id)
    if not current:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lamaran tidak ditemukan.")
    updated = current.model_copy(update={"evaluation_stage": req.stage})
    dossier_repo.save_dossier(updated)
    if req.stage != current.evaluation_stage:
        dossier_repo.record_stage_change(candidate_id, current.evaluation_stage.value, req.stage.value, req.note)
    return updated


# ============================================================================
# 3. LOWONGAN & TELEMETRI EVALUASI
# ============================================================================

@router.get(
    "/campuses",
    summary="Saran nama kampus dari master daftar kampus",
    description="Rule Screening Bagian 4: master daftar kampus hanya untuk saran isian formulir.",
)
def search_campuses(q: str = Query("", max_length=100)) -> List[Dict[str, Any]]:
    return [
        {"id": c.id, "name": c.name, "aliases": c.aliases}
        for c in campus_store.search(q)
    ]


@router.get(
    "/vacancies",
    response_model=List[JobPositionRequirement],
    summary="Daftar Semua Lowongan Pekerjaan Aktif"
)
def list_vacancies() -> List[JobPositionRequirement]:
    return [v for v in vacancy_repo.list_all() if v.is_open]


@router.get(
    "/vacancies/{vacancy_id}",
    response_model=JobPositionRequirement,
    summary="Detail Persyaratan Lowongan Pekerjaan"
)
def get_vacancy(vacancy_id: str) -> JobPositionRequirement:
    vac = vacancy_repo.get_by_id(vacancy_id)
    if not vac or not vac.is_open:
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
    min_score: Optional[int] = Query(None, ge=0, le=100, description="Ambang skor minimum"),
    user: User = Depends(require_hr),
) -> List[CandidateScoreDossier]:
    dossiers = dossier_repo.list_all_dossiers()

    if vacancy_id:
        dossiers = [d for d in dossiers if d.vacancy_id == vacancy_id]
    if visual_band:
        dossiers = [d for d in dossiers if d.visual_band == visual_band]
    if min_score is not None:
        dossiers = [d for d in dossiers if d.final_score is not None and d.final_score >= min_score]

    return dossiers


@router.get(
    "/dossiers/{candidate_id}",
    response_model=CandidateScoreDossier,
    summary="Detail Dossier Skor Penilaian Kandidat"
)
def get_dossier_detail(candidate_id: str, user: User = Depends(require_hr)) -> CandidateScoreDossier:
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
def get_candidate_contact_info(candidate_id: str, user: User = Depends(require_hr)) -> HRContactInfo:
    pii = dossier_repo.get_quarantined_pii(candidate_id)
    if not pii:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Data kontak kandidat tidak ditemukan.")
    auth_store.log_contact_access(candidate_id, user.id)
    return HRContactInfo(
        candidate_id=pii.candidate_id,
        full_name=pii.full_name,
        phone_number=pii.phone_number,
        email_address=pii.email_address,
        social_media_links=pii.social_media_links or [],
    )
