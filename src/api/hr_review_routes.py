"""
Penilaian manual HR dan perbandingannya dengan skor sistem (kalibrasi).

Daftar antrean penilaian sengaja tidak memuat skor sistem dan diurutkan menurut ID lamaran,
bukan skor, supaya HR menilai tanpa terpengaruh hasil AI. Skor sistem hanya muncul di
halaman perbandingan.
"""

from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel

from src.auth.routes import require_hr
from src.auth.store import User
from src.domain.hr_review import HrReview, HrReviewInput
from src.domain.schemas import CandidateScoreDossier
from src.screening.calibration import category, summarize
from src.storage.repository import dossier_repo, vacancy_repo

router = APIRouter(prefix="/api/v1", tags=["Penilaian HR"])


class ReviewQueueItem(BaseModel):
    application_id: str
    vacancy_id: str
    position_title: str
    has_cv: bool
    my_review: Optional[HrReview] = None
    review_count: int = 0


class CalibrationRow(BaseModel):
    application_id: str
    system_score: int
    system_category: str
    hr_score: float
    hr_category: str
    interview: Optional[bool] = None
    review_count: int
    difference: float


class CalibrationReport(BaseModel):
    vacancy_id: Optional[str] = None
    rows: List[CalibrationRow]
    not_reviewed: int
    not_scored: int
    summary: Dict[str, Any]


def _for_vacancy(dossiers: List[CandidateScoreDossier], vacancy_id: Optional[str]) -> List[CandidateScoreDossier]:
    """Sama dengan filter leaderboard: lowongan yang dilamar, lowongan utama, atau opsi program."""
    if not vacancy_id:
        return dossiers
    return [
        d
        for d in dossiers
        if vacancy_id in (d.vacancy_id, d.applied_vacancy_id) or any(o.vacancy_id == vacancy_id for o in d.program_options)
    ]


def _reviews_by_application() -> Dict[str, List[HrReview]]:
    grouped: Dict[str, List[HrReview]] = {}
    for review in dossier_repo.list_hr_reviews():
        grouped.setdefault(review.application_id, []).append(review)
    return grouped


@router.get(
    "/hr-reviews/queue",
    response_model=List[ReviewQueueItem],
    summary="Daftar lamaran untuk dinilai HR, tanpa skor sistem",
)
def review_queue(
    vacancy_id: Optional[str] = Query(None, description="Filter berdasarkan ID lowongan"),
    user: User = Depends(require_hr),
) -> List[ReviewQueueItem]:
    reviews = _reviews_by_application()
    titles: Dict[str, str] = {}
    items = []
    for d in sorted(_for_vacancy(dossier_repo.list_all_dossiers(), vacancy_id), key=lambda d: d.application_id):
        vid = d.applied_vacancy_id or d.vacancy_id
        if vid not in titles:
            vac = vacancy_repo.get_by_id(vid)
            titles[vid] = vac.position_title if vac else vid
        mine = next((r for r in reviews.get(d.application_id, []) if r.reviewer == user.username), None)
        items.append(
            ReviewQueueItem(
                application_id=d.application_id,
                vacancy_id=vid,
                position_title=titles[vid],
                has_cv=dossier_repo.get_cv_info(d.application_id) is not None,
                my_review=mine,
                review_count=len(reviews.get(d.application_id, [])),
            )
        )
    return items


@router.get(
    "/dossiers/{candidate_id}/hr-review",
    response_model=Optional[HrReview],
    summary="Penilaian HR milik akun yang sedang masuk untuk lamaran ini, atau null",
)
def get_my_review(candidate_id: str, user: User = Depends(require_hr)) -> Optional[HrReview]:
    if not dossier_repo.get_dossier(candidate_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lamaran tidak ditemukan.")
    return dossier_repo.get_hr_review(candidate_id, user.username)


@router.put(
    "/dossiers/{candidate_id}/hr-review",
    response_model=HrReview,
    summary="Menyimpan penilaian HR untuk lamaran ini (menimpa penilaian sebelumnya dari akun yang sama)",
)
def save_my_review(candidate_id: str, payload: HrReviewInput, user: User = Depends(require_hr)) -> HrReview:
    if not dossier_repo.get_dossier(candidate_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lamaran tidak ditemukan.")
    review = HrReview(
        **payload.model_dump(),
        application_id=candidate_id,
        reviewer=user.username,
        reviewer_name=user.display_name or user.username,
        updated_at=datetime.now(timezone.utc).isoformat(),
    )
    dossier_repo.save_hr_review(review)
    return review


def _combine(reviews: List[HrReview]) -> tuple:
    """(skor rata-rata, kategori terbanyak, keputusan wawancara terbanyak) dari beberapa penilai."""
    score = sum(r.score for r in reviews) / len(reviews)
    counts = Counter(r.category for r in reviews).most_common()
    cat = counts[0][0] if len(counts) == 1 or counts[0][1] > counts[1][1] else category(score)
    yes = sum(r.interview for r in reviews)
    no = len(reviews) - yes
    interview = True if yes > no else (False if no > yes else None)
    return score, cat, interview


@router.get(
    "/hr-reviews/calibration",
    response_model=CalibrationReport,
    summary="Perbandingan skor sistem dengan penilaian HR",
    description="Hanya menghitung. Tidak mengubah batas kategori, rubrik, atau skor yang tersimpan.",
)
def calibration_report(
    vacancy_id: Optional[str] = Query(None, description="Filter berdasarkan ID lowongan"),
    user: User = Depends(require_hr),
) -> CalibrationReport:
    reviews = _reviews_by_application()
    rows: List[CalibrationRow] = []
    not_reviewed = not_scored = 0
    for d in sorted(_for_vacancy(dossier_repo.list_all_dossiers(), vacancy_id), key=lambda d: d.application_id):
        mine = reviews.get(d.application_id)
        if d.final_score is None:
            not_scored += 1
            continue
        if not mine:
            not_reviewed += 1
            continue
        score, cat, interview = _combine(mine)
        rows.append(
            CalibrationRow(
                application_id=d.application_id,
                system_score=d.final_score,
                system_category=category(d.final_score),
                hr_score=round(score, 1),
                hr_category=cat,
                interview=interview,
                review_count=len(mine),
                difference=round(d.final_score - score, 1),
            )
        )
    summary = summarize(
        [{"sistem": r.system_score, "hr": r.hr_score, "kategori_hr": r.hr_category, "wawancara": r.interview} for r in rows]
    )
    return CalibrationReport(
        vacancy_id=vacancy_id, rows=rows, not_reviewed=not_reviewed, not_scored=not_scored, summary=summary
    )
