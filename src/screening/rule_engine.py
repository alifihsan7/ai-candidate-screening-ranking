"""
Penilaian kandidat dengan Jev sesuai Rule Screening CV - TIG.

Skor akhir ditentukan model (Bagian 2): diambil dari pertanyaan `skor_akhir`,
bukan dihitung dari subskor. Jev tidak menulis teks, jadi ringkasan, kelebihan,
dan kekurangan disusun kode dari jawaban Jev per kompetensi dan per kriteria.
"""

from __future__ import annotations

import asyncio
import logging
import math
from typing import Any, Dict, List, Optional, Sequence, Tuple

from src.domain.schemas import (
    CampusTierLevel,
    CandidateFormSubmission,
    CandidateScoreDossier,
    JobPositionRequirement,
    PositionOptionScore,
    SubScoreDetail,
    bonus_text,
    is_duty,
)
from src.screening.assessment_log import AssessmentRecord
from src.screening.jev_client import JevAssessor, JevUnavailableError
from src.screening.pii_gate import build_jev_state
from src.screening.rubric import (
    DIMENSIONS,
    PROGRAM_FACTORS,
    build_program_detail_questions,
    build_program_option_questions,
    build_single_questions,
    campus_tier_applies,
    normalized,
)

logger = logging.getLogger(__name__)

FALLBACK_RATIO = 0.85
MET_THRESHOLD = 0.6
UNMET_THRESHOLD = 0.4

_TIER_FROM_LABEL = {
    "tier_1": CampusTierLevel.TIER_1,
    "tier_2": CampusTierLevel.TIER_2,
    "tier_3": CampusTierLevel.TIER_3,
    "di_luar_daftar": CampusTierLevel.UNLISTED,
}


class IncompleteAnswerError(RuntimeError):
    """Jawaban Jev tidak memuat pertanyaan yang wajib ada."""


def round_half_up(value: float) -> int:
    return int(math.floor(value + 0.5))


def pending_dossier(
    application_id: str, vacancy_id: str, *, failed: bool = False, error: Optional[str] = None
) -> CandidateScoreDossier:
    """Lamaran yang skornya belum tersedia (Rule Bagian 6: "Belum dinilai")."""
    return CandidateScoreDossier(
        application_id=application_id,
        vacancy_id=vacancy_id,
        final_score=None,
        visual_band=CandidateScoreDossier.compute_visual_band(None),
        executive_summary=(
            "Belum dinilai: penilaian AI gagal dan akan dicoba lagi."
            if failed
            else "Belum dinilai: penilaian AI sedang berjalan."
        ),
        scoring_engine="jev",
        assessment_status="gagal" if failed else "menunggu",
        assessment_error=error,
    )


def describe_failure(exc: BaseException) -> str:
    """Penyebab gagal untuk HR, tanpa isi permintaan atau data kandidat."""
    cause = exc.__cause__ or exc
    name = type(cause).__name__
    if "Timeout" in name or "Connection" in name:
        return "Layanan Jev tidak dapat dihubungi atau terlalu lama menjawab."
    if "RateLimit" in name:
        return "Batas permintaan ke Jev tercapai."
    if isinstance(exc, IncompleteAnswerError):
        return "Jawaban Jev tidak lengkap."
    return f"Jev menolak atau gagal memproses permintaan ({name})."


# Lowongan reguler

def _score(record: AssessmentRecord, name: str) -> float:
    answer = record.answers.get(name)
    if not answer or answer.get("type") != "score":
        raise IncompleteAnswerError(f"Jawaban '{name}' tidak ada")
    return normalized(answer)


def _sub_scores(record: AssessmentRecord) -> SubScoreDetail:
    subs = {name: round(_score(record, name), 1) for name in DIMENSIONS}
    return SubScoreDetail(
        score_skills=subs["skor_keahlian"],
        score_experience=subs["skor_pengalaman"],
        score_education=subs["skor_pendidikan"],
        score_preference=subs["skor_preferensi"],
    )


def dossier_from_single_record(
    record: AssessmentRecord, requirement: JobPositionRequirement
) -> CandidateScoreDossier:
    sub_detail = _sub_scores(record)
    subs = {
        "skor_keahlian": sub_detail.score_skills,
        "skor_pengalaman": sub_detail.score_experience,
        "skor_pendidikan": sub_detail.score_education,
        "skor_preferensi": sub_detail.score_preference,
    }
    final_score = max(0, min(100, round_half_up(_score(record, "skor_akhir"))))
    band = CandidateScoreDossier.compute_visual_band(final_score)

    tier = CampusTierLevel.NEUTRALIZED
    if campus_tier_applies(requirement):
        choice = record.answers.get("tier_kampus", {}).get("choice")
        tier = _TIER_FROM_LABEL.get(choice, CampusTierLevel.UNLISTED)

    met: List[str] = []
    unmet: List[str] = []
    required_total = 0
    items = [("kompetensi", "kompetensi kunci", c) for c in requirement.key_competencies] + [
        ("kualifikasi", "kualifikasi", q) for q in requirement.key_qualifications
    ]
    counters = {"kompetensi": 0, "kualifikasi": 0}
    for prefix, label, text in items:
        idx = counters[prefix]
        counters[prefix] += 1
        if prefix == "kualifikasi" and is_duty(text):
            continue  # tanggung jawab hanya tampilan, tidak dinilai
        answer = record.answers.get(f"{prefix}_{idx}")
        if not answer or answer.get("type") != "noul":
            continue
        probability = float(answer["noul"])
        bonus = bonus_text(text) if prefix == "kualifikasi" else None
        if bonus is not None:
            # Nilai tambah hanya bisa menjadi kelebihan; tidak terpenuhi bukan kekurangan
            if probability >= MET_THRESHOLD:
                met.append(f"Memiliki nilai tambah: {bonus}")
            continue
        required_total += 1
        if probability >= MET_THRESHOLD:
            met.append(f"Memenuhi {label}: {text}")
        elif probability < UNMET_THRESHOLD:
            unmet.append(f"Belum terlihat bukti {label}: {text}")

    ranked = sorted(subs.items(), key=lambda kv: kv[1], reverse=True)
    best_name, best_value = ranked[0]
    worst_name, worst_value = ranked[-1]
    kelebihan = [f"Subskor tertinggi: {DIMENSIONS[best_name]} ({best_value:.0f})", *met[:4]]
    kekurangan = [f"Subskor terendah: {DIMENSIONS[worst_name]} ({worst_value:.0f})", *unmet[:4]]

    met_required = sum(1 for m in met if not m.startswith("Memiliki nilai tambah:"))
    summary = (
        f"Skor kecocokan {final_score} ({band.value}) untuk posisi {requirement.position_title}. "
        f"Terkuat di {DIMENSIONS[best_name]}, terlemah di {DIMENSIONS[worst_name]}."
    )
    if required_total:
        summary += f" {met_required} dari {required_total} kompetensi dan kualifikasi kunci terpenuhi."

    return CandidateScoreDossier(
        application_id=record.application_id,
        vacancy_id=requirement.vacancy_id,
        final_score=final_score,
        visual_band=band,
        sub_scores=sub_detail,
        resolved_campus_tier=tier,
        executive_summary=summary,
        kelebihan=kelebihan,
        kekurangan=kekurangan,
        scoring_engine="jev",
        assessment_id=record.assessment_id,
    )


async def assess_single(
    assessor: JevAssessor,
    submission: CandidateFormSubmission,
    requirement: JobPositionRequirement,
    *,
    force: bool = False,
) -> CandidateScoreDossier:
    """Menilai lamaran reguler. Bila Jev gagal, mengembalikan dossier "Belum dinilai"."""
    state = build_jev_state(submission, include_campus=campus_tier_applies(requirement))
    try:
        record = await assessor.run(
            application_id=submission.application_id,
            requirement=requirement,
            state=state,
            questions=build_single_questions(requirement),
            mode="rule_single",
            force=force,
        )
        return dossier_from_single_record(record, requirement)
    except (JevUnavailableError, IncompleteAnswerError) as exc:
        logger.error(
            "Penilaian Jev gagal untuk %s (%s): %s; penyebab: %s",
            submission.application_id,
            requirement.vacancy_id,
            exc,
            exc.__cause__,
        )
        return pending_dossier(
            submission.application_id, requirement.vacancy_id, failed=True, error=describe_failure(exc)
        )


# Lowongan program / multi-posisi (Rule Bagian 7)

def _option_result(record: AssessmentRecord) -> Tuple[int, str]:
    score = max(0, min(100, round_half_up(_score(record, "skor_posisi"))))
    strong = PROGRAM_FACTORS.get(record.answers.get("faktor_terkuat", {}).get("choice", ""), "")
    weak = PROGRAM_FACTORS.get(record.answers.get("faktor_terlemah", {}).get("choice", ""), "")
    parts = []
    if strong:
        parts.append(f"Paling sesuai: {strong}")
    if weak:
        parts.append(f"paling kurang: {weak}")
    rationale = "; ".join(parts) + "." if parts else "Dinilai dari ringkasan persyaratan posisi."
    return score, rationale


def resolve_program(
    options: Sequence[JobPositionRequirement],
    scored: Dict[str, Tuple[int, str]],
    priority_ids: Sequence[str],
) -> Tuple[Optional[str], List[PositionOptionScore]]:
    """Menetapkan skor utama, prioritas, dan fallback 85%.

    Mengembalikan (vacancy_id utama, daftar skor opsi). Vacancy utama None
    berarti skor utama tidak tersedia, sehingga lamaran "Belum dinilai".
    """
    order = {opt.vacancy_id: i for i, opt in enumerate(options)}
    chosen = [pid for pid in priority_ids if pid in order][:2]

    if chosen:
        primary_id: Optional[str] = chosen[0] if chosen[0] in scored else None
    else:
        primary_id = max(scored, key=lambda vid: (scored[vid][0], -order[vid])) if scored else None
    if primary_id is None:
        return None, []

    primary_score = scored[primary_id][0]
    fallback = round_half_up(FALLBACK_RATIO * primary_score)

    results: Dict[str, PositionOptionScore] = {}
    for opt in options:
        if opt.vacancy_id in scored:
            score, rationale = scored[opt.vacancy_id]
            is_fallback = False
        else:
            score = fallback
            rationale = "Opsi ini tidak mendapat penilaian dari model AI; skor ditetapkan 85% dari skor utama."
            is_fallback = True
        results[opt.vacancy_id] = PositionOptionScore(
            position_title=opt.position_title,
            vacancy_id=opt.vacancy_id,
            score=score,
            is_fallback_score=is_fallback,
            brief_rationale=rationale,
        )

    by_score = sorted(order, key=lambda vid: (-results[vid].score, order[vid]))
    if chosen:
        priorities = list(chosen)
        auto = [vid for vid in by_score if vid not in priorities][: 2 - len(priorities)]
    else:
        priorities = []
        auto = by_score[:2]

    for level, vid in enumerate(priorities + auto, start=1):
        results[vid] = results[vid].model_copy(update={"priority_level": level, "is_auto_priority": vid in auto})

    ranked = sorted(results.values(), key=lambda r: (r.priority_level or 3, -r.score, order[r.vacancy_id or ""]))
    return primary_id, ranked


async def assess_program(
    assessor: JevAssessor,
    submission: CandidateFormSubmission,
    options: Sequence[JobPositionRequirement],
    *,
    priority_ids: Sequence[str] = (),
    applied_vacancy_id: str,
    force: bool = False,
) -> CandidateScoreDossier:
    """Menilai kandidat terhadap semua opsi posisi program sekaligus."""
    state = build_jev_state(submission, include_campus=False)

    failures: List[str] = []

    async def one(opt: JobPositionRequirement) -> Tuple[str, Optional[Tuple[int, str]]]:
        try:
            record = await assessor.run(
                application_id=submission.application_id,
                requirement=opt,
                state=state,
                questions=build_program_option_questions(opt),
                mode="rule_program_option",
                force=force,
            )
            return opt.vacancy_id, _option_result(record)
        except (JevUnavailableError, IncompleteAnswerError) as exc:
            logger.error(
                "Penilaian Jev gagal untuk %s opsi %s: %s; penyebab: %s",
                submission.application_id,
                opt.vacancy_id,
                exc,
                exc.__cause__,
            )
            failures.append(describe_failure(exc))
            return opt.vacancy_id, None

    pairs = await asyncio.gather(*(one(opt) for opt in options))
    scored = {vid: result for vid, result in pairs if result is not None}

    primary_id, ranked = resolve_program(options, scored, priority_ids)
    if primary_id is None:
        return pending_dossier(
            submission.application_id,
            applied_vacancy_id,
            failed=True,
            error=failures[0] if failures else "Skor utama tidak tersedia.",
        )

    primary = next(r for r in ranked if r.vacancy_id == primary_id)
    band = CandidateScoreDossier.compute_visual_band(primary.score)
    fallback_count = sum(1 for r in ranked if r.is_fallback_score)
    summary = (
        f"Skor utama {primary.score} ({band.value}) untuk {primary.position_title}, "
        f"dinilai terhadap {len(ranked)} opsi posisi program."
    )
    if fallback_count:
        summary += f" {fallback_count} opsi memakai skor 85% dari skor utama."

    # Rincian 4 subskor untuk opsi utama (Rule Bagian 1). Hanya informasi:
    # skor utama di atas tetap dari penilaian ringkasan persyaratan (Bagian 7).
    primary_requirement = next(opt for opt in options if opt.vacancy_id == primary_id)
    sub_scores: Optional[SubScoreDetail] = None
    try:
        detail = await assessor.run(
            application_id=submission.application_id,
            requirement=primary_requirement,
            state=state,
            questions=build_program_detail_questions(primary_requirement),
            mode="rule_program_detail",
            force=force,
        )
        sub_scores = _sub_scores(detail)
    except (JevUnavailableError, IncompleteAnswerError) as exc:
        logger.error(
            "Rincian subskor Jev gagal untuk %s opsi %s: %s; penyebab: %s",
            submission.application_id,
            primary_id,
            exc,
            exc.__cause__,
        )
        summary += " Rincian subskor belum tersedia; minta penilaian ulang untuk mencoba lagi."

    return CandidateScoreDossier(
        application_id=submission.application_id,
        vacancy_id=primary_id,
        final_score=primary.score,
        visual_band=band,
        sub_scores=sub_scores,
        resolved_campus_tier=CampusTierLevel.NEUTRALIZED,
        executive_summary=summary,
        kelebihan=[f"{r.position_title} ({r.score}): {r.brief_rationale}" for r in ranked if not r.is_fallback_score][:3],
        kekurangan=[
            f"{r.position_title}: tidak dinilai model AI, skor 85% dari skor utama"
            for r in ranked
            if r.is_fallback_score
        ],
        scoring_engine="jev",
        program_options=ranked,
        applied_vacancy_id=applied_vacancy_id,
        requested_priority_ids=list(priority_ids),
    )
