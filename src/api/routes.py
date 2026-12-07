"""
TIG Recruitment Screening - FastAPI Web Router & Endpoints
Kode Referensi RFC: SPEC-TIG-2026-RECRUIT-01
Doktrin: Form-First, Anti-Bias PII Isolation, Deterministic 4-Dimension Scoring, Zero Knockout
"""

from __future__ import annotations
import logging
import uuid
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, Query, Response, UploadFile, status
from pydantic import BaseModel, Field

from src.domain.schemas import (
    CandidateFormSubmission,
    CandidateScoreDossier,
    JobPositionRequirement,
    RecruitmentStage,
    SubmissionReceipt,
    VisualScoreBand,
)
from src.screening.jev_client import JevAssessor, JevClient
from src.screening.narrator import Narrator, NarratorSettings, narrate
from src.screening.pii_gate import build_jev_state
from src.screening.trace import build_trace, pick_record
from src.screening.rule_engine import (
    assess_program,
    assess_single,
    pending_dossier,
)
import asyncio

from src.ingestion.document_reader import read_document
from src.ingestion.extractor import (
    UNREADABLE_CV_MESSAGE,
    has_readable_text,
    parse_cv_text_to_draft_form,
)
from src.ingestion.cv_parser import split_sections
from src.ingestion.jev_checks import check_draft_with_jev
from src.ingestion.llm_extractor import extract_with_genai, extractor_settings
from src.ingestion.sanitizer import (
    sanitize_and_isolate_pii,
)
from src.applicants.routes import MAX_CV_BYTES, cv_content_type, cv_download_response, require_applicant
from src.applicants.store import Applicant
from src.applicants.store import applicant_store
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

# Rule Screening: penilaian selalu dilakukan model AI (Jev). Mesin rumus lama sudah
# dihapus (keputusan pemilik produk, 18 November 2026; breakdown 2.5).


_assessment_store = assessment_store
_assessor: Optional[JevAssessor] = None
_jev_client: Optional[JevClient] = None


def get_jev_client() -> JevClient:
    global _jev_client
    if _jev_client is None:
        _jev_client = JevClient.from_env()
    return _jev_client


_narrator: Optional[Narrator] = None
_narrator_loaded = False


def get_narrator() -> Optional[Narrator]:
    """Penulis ringkasan AI generatif; None bila NARRATOR_BASE_URL/NARRATOR_MODEL kosong."""
    global _narrator, _narrator_loaded
    if not _narrator_loaded:
        settings = NarratorSettings.from_env()
        _narrator = Narrator(settings) if settings else None
        _narrator_loaded = True
    return _narrator


async def _with_narrative(
    dossier: CandidateScoreDossier, submission: CandidateFormSubmission, requirement: JobPositionRequirement
) -> CandidateScoreDossier:
    if dossier.final_score is None:
        return dossier
    try:
        return await narrate(get_narrator(), dossier, requirement, build_jev_state(submission, include_campus=False))
    except Exception:  # noqa: BLE001 - skor tetap tersimpan dengan kalimat susunan kode
        logger.exception("Penulis ringkasan gagal untuk %s", submission.application_id)
        return dossier


def get_assessor() -> JevAssessor:
    global _assessor
    if _assessor is None:
        _assessor = JevAssessor(get_jev_client(), _assessment_store)
    return _assessor


async def _with_genai_extraction(cv_text: str, draft: Dict[str, Any]) -> Dict[str, Any]:
    """Isian bagian non-pribadi oleh AI generatif bila aktif; gagal = draf pembaca kode."""
    settings = extractor_settings()
    if settings is None:
        return draft
    try:
        return await extract_with_genai(split_sections(cv_text), draft, settings)
    except Exception:  # noqa: BLE001 - draf pembaca kode tetap dipakai
        logger.exception("Ekstraksi CV dengan AI generatif gagal")
        return draft


async def _finish_draft(draft: Dict[str, Any], *, used_ocr: bool) -> Dict[str, Any]:
    """Pengecekan Jev, catatan untuk kandidat, lalu buang kolom internal."""
    if draft.get("experiences") or draft.get("_education_sources"):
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
    if draft.pop("_extracted_by", None) == "genai":
        notes.append(
            "Pendidikan, pengalaman, proyek, keahlian, dan bahasa diisi dengan bantuan AI dari CV kamu. "
            "Nama dan kontak tidak dikirim ke AI. Periksa kembali semua isian sebelum mengirim."
        )
    missing = _missing_fields(draft)
    if missing:
        notes.append("Tidak ditemukan di CV, mohon lengkapi sendiri: " + "; ".join(missing) + ".")
    draft.pop("_education_sources", None)
    return draft


def _missing_fields(draft: Dict[str, Any]) -> List[str]:
    """Kolom penting yang masih kosong setelah CV dibaca, supaya kandidat tahu yang harus diisi."""
    out: List[str] = []
    edus = [e for e in draft.get("educations") or [] if e.get("institution_name") or e.get("major")]
    if not edus:
        out.append("riwayat pendidikan")
    else:
        top = edus[0]
        for key, label in (("major", "jurusan"), ("gpa", "IPK"), ("graduation_year", "tahun lulus"), ("degree_level", "jenjang")):
            # SMA/SMK tidak punya IPK, jadi kolom itu tidak ditagih
            if key == "gpa" and top.get("degree_level") == "SMA/SMK":
                continue
            if top.get(key) in (None, ""):
                out.append(f"{label} pendidikan terakhir")
    exps = draft.get("experiences") or []
    for key, label in (("company_name", "nama perusahaan"), ("duration_months", "durasi kerja"),
                       ("job_scope_description", "uraian pekerjaan")):
        count = sum(1 for e in exps if e.get(key) in (None, ""))
        if count:
            out.append(f"{label} ({count} dari {len(exps)} pengalaman)")
    if not draft.get("skills"):
        out.append("keahlian")
    pref = draft.get("preference") or {}
    if pref.get("expected_salary") in (None, ""):
        out.append("gaji yang diharapkan")
    if not pref.get("current_domicile"):
        out.append("kota domisili")
    return out


# Request & response models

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


MAX_ASSESSMENT_ATTEMPTS = 3


def _new_application_id() -> str:
    """ID lamaran selalu dibuat server, tidak pernah diambil dari isian pelamar."""
    while True:
        app_id = f"APP-{uuid.uuid4().hex[:10].upper()}"
        if dossier_repo.get_dossier(app_id) is None:
            return app_id


def _carry_over(new: CandidateScoreDossier, application_id: str, *, attempted: bool = False) -> CandidateScoreDossier:
    """Status HR, lowongan yang dilamar, dan pilihan prioritas tidak berubah karena penilaian (ulang)."""
    previous = dossier_repo.get_dossier(application_id)
    if previous is None:
        return new
    update: Dict[str, Any] = {
        "evaluation_stage": previous.evaluation_stage,
        "applied_vacancy_id": new.applied_vacancy_id or previous.applied_vacancy_id,
        "requested_priority_ids": new.requested_priority_ids or previous.requested_priority_ids,
        "assessment_attempts": previous.assessment_attempts + (1 if attempted else 0),
    }
    return new.model_copy(update=update)


async def _run_jev_single(submission: CandidateFormSubmission, vacancy: JobPositionRequirement, force: bool) -> None:
    try:
        dossier = await assess_single(get_assessor(), submission, vacancy, force=force)
        dossier = await _with_narrative(dossier, submission, vacancy)
    except Exception as exc:  # noqa: BLE001 - lamaran tetap "Belum dinilai", ditandai gagal
        logger.exception("Penilaian Jev gagal untuk %s", submission.application_id)
        dossier = pending_dossier(submission.application_id, vacancy.vacancy_id, failed=True, error=type(exc).__name__)
    dossier = dossier.model_copy(update={"applied_vacancy_id": vacancy.vacancy_id})
    dossier_repo.save_dossier(_carry_over(dossier, submission.application_id, attempted=True))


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
        primary = next((o for o in options if o.vacancy_id == dossier.vacancy_id), None)
        if primary is not None:
            dossier = await _with_narrative(dossier, submission, primary)
    except Exception as exc:  # noqa: BLE001 - lamaran tetap "Belum dinilai", ditandai gagal
        logger.exception("Penilaian Jev program gagal untuk %s", submission.application_id)
        dossier = pending_dossier(submission.application_id, applied_vacancy_id, failed=True, error=type(exc).__name__)
    dossier = dossier.model_copy(
        update={"applied_vacancy_id": applied_vacancy_id, "requested_priority_ids": list(priority_ids)}
    )
    dossier_repo.save_dossier(_carry_over(dossier, submission.application_id, attempted=True))


async def _run_assessment(application_id: str, *, force: bool) -> bool:
    """Menjalankan penilaian Jev untuk lamaran yang tersimpan. False bila data lamaran tidak lengkap."""
    current = dossier_repo.get_dossier(application_id)
    submission = dossier_repo.get_submission(application_id)
    if not current or not submission:
        return False
    vac = vacancy_repo.get_by_id(current.applied_vacancy_id or submission.vacancy_id)
    if not vac:
        return False
    if vac.is_program_vacancy:
        await _run_jev_program(
            submission, _program_options(vac), list(current.requested_priority_ids), vac.vacancy_id, force
        )
    else:
        await _run_jev_single(submission, vac, force)
    return True


async def resume_assessments(*, include_failed: bool) -> int:
    """Melanjutkan penilaian yang terputus (layanan dimulai ulang) dan mencoba lagi yang gagal.

    Rule Bagian 6: lamaran tetap "Belum dinilai" sampai skor tersedia; tidak ada skor pengganti.
    """
    count = 0
    for dossier in dossier_repo.list_all_dossiers():
        due = dossier.assessment_status == "menunggu" or (
            include_failed
            and dossier.assessment_status == "gagal"
            and dossier.assessment_attempts < MAX_ASSESSMENT_ATTEMPTS
        )
        if due and await _run_assessment(dossier.application_id, force=False):
            count += 1
    return count


# Paradigma form-first: ekstraksi dokumen menjadi draf formulir

def _keep_uploaded_cv(draft: Dict[str, Any], applicant: Applicant, filename: str, content: bytes) -> None:
    """Menyimpan berkas CV (terenkripsi) dan memberi kode `cv_token`; berkas baru tertaut saat lamaran dikirim."""
    token = uuid.uuid4().hex
    try:
        dossier_repo.save_pending_cv(token, applicant.id, filename, cv_content_type(filename, content), content)
    except Exception:  # noqa: BLE001 - pembacaan CV tetap berhasil walau berkas gagal disimpan
        logger.exception("Gagal menyimpan berkas CV pelamar")
        return
    draft["cv_token"] = token


def _attach_cv(cv_token: Any, applicant: Applicant, application_id: str) -> None:
    if not isinstance(cv_token, str) or not cv_token:
        return
    try:
        if not dossier_repo.attach_cv(cv_token, applicant.id, application_id):
            logger.warning("CV tidak ditautkan ke lamaran %s (kode tidak dikenal atau sudah terpakai)", application_id)
    except Exception:  # noqa: BLE001 - lamaran tetap tersimpan
        logger.exception("Gagal menautkan CV ke lamaran %s", application_id)


@router.post(
    "/extract-draft",
    summary="Ekstraksi CV (PDF/Word) menjadi Draf Formulir Digital",
    description="Membaca berkas CV dan mengisi formulir otomatis untuk ditinjau dan diperbaiki oleh kandidat sebelum disubmit."
)
async def extract_cv_to_draft_form(
    file: UploadFile = File(...),
    vacancy_id: str = Query(default="VAC-BE-01", description="ID lowongan tujuan"),
    applicant: Applicant = Depends(require_applicant),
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
    if len(content) > MAX_CV_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Ukuran CV maksimal 10 MB. Kecilkan berkasnya atau isi formulir secara manual.",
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

    # ID lamaran dibuat server saat formulir dikirim, bukan saat draf dibuat
    app_id = ""
    draft_form = parse_cv_text_to_draft_form(
        cv_text=result.text,
        application_id=app_id,
        vacancy_id=vacancy_id,
    )
    draft_form = await _with_genai_extraction(result.text, draft_form)
    draft_form = await _finish_draft(draft_form, used_ocr=result.used_ocr)
    _keep_uploaded_cv(draft_form, applicant, file.filename or "cv.pdf", content)

    return {
        "status": "success",
        "message": "CV sudah dibaca dan formulir terisi. Periksa semua isian sebelum mengirim.",
        "draft_form": draft_form
    }


@router.post(
    "/extract-draft-text",
    summary="Ekstraksi Teks Mentah CV menjadi Draf Formulir Digital"
)
async def extract_raw_text_to_draft_form(
    payload: ExtractTextPayload, applicant: Applicant = Depends(require_applicant)
) -> Dict[str, Any]:
    app_id = ""
    vac_id = payload.vacancy_id or "VAC-BE-01"

    draft_form = parse_cv_text_to_draft_form(
        cv_text=payload.raw_text,
        application_id=app_id,
        vacancy_id=vac_id,
    )
    draft_form = await _with_genai_extraction(payload.raw_text, draft_form)
    draft_form = await _finish_draft(draft_form, used_ocr=False)

    return {
        "status": "success",
        "message": "Teks CV sudah dibaca dan formulir terisi. Periksa semua isian sebelum mengirim.",
        "draft_form": draft_form
    }


# Submit formulir terstruktur & penilaian 4-dimensi deterministik

@router.post(
    "/candidates/submit",
    response_model=SubmissionReceipt,
    summary="Kirim formulir lamaran lowongan reguler",
    description=(
        "Memisahkan data pribadi lalu menilai formulir. Penilaian Jev berjalan di latar dan dossier"
        " berstatus 'Belum Dinilai' sampai Jev selesai."
    ),
)
def submit_and_evaluate_candidate(
    form_payload: Dict[str, Any],
    background_tasks: BackgroundTasks,
    applicant: Applicant = Depends(require_applicant),
) -> SubmissionReceipt:
    form_payload = {**form_payload, "application_id": _new_application_id()}
    form_payload.pop("candidate_id", None)
    cv_token = form_payload.pop("cv_token", None)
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
    _attach_cv(cv_token, applicant, clean_submission.application_id)

    dossier = pending_dossier(clean_submission.application_id, vac.vacancy_id)
    background_tasks.add_task(_run_jev_single, clean_submission, vac, False)

    dossier_repo.save_dossier(dossier.model_copy(update={"applied_vacancy_id": vac.vacancy_id}))
    applicant_store.link_application(applicant.id, clean_submission.application_id)
    return SubmissionReceipt(application_id=clean_submission.application_id, vacancy_id=vac.vacancy_id)


@router.post(
    "/candidates/submit-multi",
    response_model=SubmissionReceipt,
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
    applicant: Applicant = Depends(require_applicant),
) -> SubmissionReceipt:
    form = {**req.candidate_form, "application_id": _new_application_id()}
    form.pop("candidate_id", None)
    cv_token = form.pop("cv_token", None)
    try:
        quarantined_pii, clean_submission = sanitize_and_isolate_pii(form)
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
    _attach_cv(cv_token, applicant, clean_submission.application_id)

    dossier = pending_dossier(clean_submission.application_id, vac.vacancy_id).model_copy(
        update={"applied_vacancy_id": vac.vacancy_id, "requested_priority_ids": list(req.priority_ids)}
    )
    background_tasks.add_task(
        _run_jev_program, clean_submission, options, list(req.priority_ids), vac.vacancy_id, False
    )

    dossier_repo.save_dossier(dossier)
    applicant_store.link_application(applicant.id, clean_submission.application_id)
    return SubmissionReceipt(application_id=clean_submission.application_id, vacancy_id=vac.vacancy_id)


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
    vac = vacancy_repo.get_by_id(current.applied_vacancy_id or submission.vacancy_id)
    if not vac:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lowongan tidak ditemukan.")
    priority_ids = list(current.requested_priority_ids)
    keep = {
        "evaluation_stage": current.evaluation_stage,
        "applied_vacancy_id": vac.vacancy_id,
        "requested_priority_ids": priority_ids,
        "assessment_attempts": 0,  # permintaan HR memulai hitungan percobaan dari awal
    }

    dossier = pending_dossier(candidate_id, current.vacancy_id).model_copy(update=keep)
    dossier_repo.save_dossier(dossier)
    if vac.is_program_vacancy:
        background_tasks.add_task(
            _run_jev_program, submission, _program_options(vac), priority_ids, vac.vacancy_id, True
        )
    else:
        background_tasks.add_task(_run_jev_single, submission, vac, True)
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
        note = (req.note or "").strip() or None
        dossier_repo.record_stage_change(
            candidate_id, current.evaluation_stage.value, req.stage.value, note, user.username
        )
    return updated


@router.get(
    "/dossiers/{candidate_id}/history",
    summary="Riwayat perubahan status kandidat oleh HR",
)
def get_stage_history(candidate_id: str, user: User = Depends(require_hr)) -> List[Dict[str, Any]]:
    if not dossier_repo.get_dossier(candidate_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lamaran tidak ditemukan.")
    return dossier_repo.stage_history(candidate_id)


@router.get(
    "/dossiers/{candidate_id}/assessment",
    summary="Jejak penilaian AI: jawaban Jev per pertanyaan",
)
def get_assessment_trace(candidate_id: str, user: User = Depends(require_hr)) -> Dict[str, Any]:
    dossier = dossier_repo.get_dossier(candidate_id)
    if not dossier:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lamaran tidak ditemukan.")
    record = pick_record(get_assessor().history(candidate_id), dossier.assessment_id)
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Belum ada catatan penilaian.")
    return build_trace(record)


# Lowongan & telemetri evaluasi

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


# Bobot penilaian dan daftar tier kampus tidak boleh sampai ke pelamar (breakdown 1.7).
_PUBLIC_VACANCY_EXCLUDE = {"weights", "campus_tiers"}


@router.get(
    "/vacancies",
    response_model=List[JobPositionRequirement],
    response_model_exclude={"__all__": _PUBLIC_VACANCY_EXCLUDE},
    summary="Daftar Semua Lowongan Pekerjaan Aktif"
)
def list_vacancies() -> List[JobPositionRequirement]:
    return [v for v in vacancy_repo.list_all() if v.is_open]


@router.get(
    "/vacancies/{vacancy_id}",
    response_model=JobPositionRequirement,
    response_model_exclude=_PUBLIC_VACANCY_EXCLUDE,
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
        # Lamaran program bisa berpindah ke posisi prioritas 1 setelah dinilai;
        # tetap tampil di lowongan yang dilamar dan di setiap opsi programnya.
        dossiers = [
            d
            for d in dossiers
            if vacancy_id in (d.vacancy_id, d.applied_vacancy_id)
            or any(o.vacancy_id == vacancy_id for o in d.program_options)
        ]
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
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Data kandidat tidak ditemukan.")
    return dossier


class FormContact(BaseModel):
    full_name: str
    phone_number: str
    email_address: str
    social_media_links: List[str] = []
    birth_date: Optional[str] = None
    gender: Optional[str] = None
    religion: Optional[str] = None


class ApplicationFormView(CandidateFormSubmission):
    """Formulir lamaran seperti yang dikirim pelamar, ditambah data kontaknya."""

    contact: Optional[FormContact] = None
    cv: Optional[Dict[str, Any]] = None


@router.get(
    "/dossiers/{candidate_id}/cv",
    summary="Unduh berkas CV pelamar (khusus Recruiter)",
)
def download_application_cv(candidate_id: str, inline: bool = False, user: User = Depends(require_hr)) -> Response:
    stored = dossier_repo.get_cv(candidate_id)
    if not stored:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="CV tidak tersimpan untuk lamaran ini.")
    return cv_download_response(stored, inline)


@router.get(
    "/dossiers/{candidate_id}/cv-info",
    summary="Nama dan ukuran berkas CV pelamar, atau null bila tidak tersimpan (khusus Recruiter)",
)
def get_application_cv_info(candidate_id: str, user: User = Depends(require_hr)) -> Optional[Dict[str, Any]]:
    return dossier_repo.get_cv_info(candidate_id)


@router.get(
    "/dossiers/{candidate_id}/form",
    response_model=ApplicationFormView,
    summary="Formulir lamaran lengkap seperti yang dikirim pelamar, termasuk data diri; pembukaannya dicatat",
)
def get_application_form(candidate_id: str, user: User = Depends(require_hr)) -> ApplicationFormView:
    submission = dossier_repo.get_submission(candidate_id)
    if not submission:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Formulir lamaran tidak ditemukan.")
    pii = dossier_repo.get_quarantined_pii(candidate_id)
    contact = None
    if pii:
        contact = FormContact(
            full_name=pii.full_name,
            phone_number=pii.phone_number,
            email_address=pii.email_address,
            social_media_links=pii.social_media_links or [],
            birth_date=pii.birth_date,
            gender=pii.gender,
            religion=pii.religion,
        )
        auth_store.log_contact_access(candidate_id, user.id, "kontak")
    return ApplicationFormView(**submission.model_dump(), contact=contact, cv=dossier_repo.get_cv_info(candidate_id))
