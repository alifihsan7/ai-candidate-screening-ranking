"""Penilaian manual HR dan perbandingannya dengan skor sistem. Semua data sintetis."""

from __future__ import annotations

import uuid

import pytest
from starlette.testclient import TestClient

from auth_helpers import ensure_user, login_as_hr
from src.api.main import app
from src.domain.schemas import CandidateScoreDossier
from src.screening.calibration import category, summarize
from src.screening.rule_engine import pending_dossier
from src.storage.repository import dossier_repo

VAC = "VAC-UJI-HR"


def _dossier(score):
    app_id = f"APP-HR-{uuid.uuid4().hex[:8]}"
    d = pending_dossier(app_id, VAC)
    if score is not None:
        d = d.model_copy(
            update={"final_score": score, "visual_band": CandidateScoreDossier.compute_visual_band(score), "assessment_status": "selesai"}
        )
    dossier_repo.save_dossier(d)
    return app_id


def _review(score, cat, interview=True, **extra):
    return {"score": score, "category": cat, "interview": interview, **extra}


@pytest.fixture()
def hr():
    c = TestClient(app)
    login_as_hr(c)
    return c


@pytest.fixture()
def clean_vacancy():
    yield
    dossier_repo.delete_for_vacancy(VAC)


def test_review_requires_login():
    res = TestClient(app).put(f"/api/v1/dossiers/{_dossier(70)}/hr-review", json=_review(70, "Sedang"))
    assert res.status_code == 401
    dossier_repo.delete_for_vacancy(VAC)


def test_save_and_read_own_review(hr, clean_vacancy):
    app_id = _dossier(62)
    assert hr.get(f"/api/v1/dossiers/{app_id}/hr-review").json() is None

    res = hr.put(
        f"/api/v1/dossiers/{app_id}/hr-review",
        json=_review(85, "Tinggi", level_skills=100, level_experience=75, note="  Cocok untuk tim backend  "),
    )
    assert res.status_code == 200, res.text
    saved = res.json()
    assert saved["reviewer"] == "hr.uji" and saved["note"] == "Cocok untuk tim backend"

    # simpan lagi menimpa, bukan menambah
    hr.put(f"/api/v1/dossiers/{app_id}/hr-review", json=_review(80, "Tinggi", interview=False))
    mine = hr.get(f"/api/v1/dossiers/{app_id}/hr-review").json()
    assert mine["score"] == 80 and mine["interview"] is False and mine["level_skills"] is None


@pytest.mark.parametrize(
    "body",
    [
        _review(101, "Tinggi"),
        _review(70, "Bagus"),
        _review(70, "Sedang", level_skills=60),
        {"score": 70, "category": "Sedang"},
    ],
)
def test_invalid_review_is_rejected(hr, clean_vacancy, body):
    assert hr.put(f"/api/v1/dossiers/{_dossier(50)}/hr-review", json=body).status_code == 422


def test_unknown_application_is_404(hr):
    assert hr.put("/api/v1/dossiers/APP-TIDAK-ADA/hr-review", json=_review(50, "Sedang")).status_code == 404


def test_queue_hides_system_scores_and_ranking(hr, clean_vacancy):
    ids = [_dossier(s) for s in (95, 10, None)]
    hr.put(f"/api/v1/dossiers/{ids[1]}/hr-review", json=_review(40, "Rendah", interview=False))

    queue = hr.get("/api/v1/hr-reviews/queue", params={"vacancy_id": VAC}).json()
    assert [q["application_id"] for q in queue] == sorted(ids)  # urut ID, bukan skor
    for item in queue:
        assert set(item) == {"application_id", "vacancy_id", "position_title", "has_cv", "my_review", "review_count"}
    reviewed = next(q for q in queue if q["application_id"] == ids[1])
    assert reviewed["my_review"]["score"] == 40 and reviewed["review_count"] == 1


def test_reviews_of_other_hr_are_not_overwritten_and_are_averaged(hr, clean_vacancy):
    app_id = _dossier(60)
    hr.put(f"/api/v1/dossiers/{app_id}/hr-review", json=_review(90, "Tinggi"))

    ensure_user("hr.kedua", "sandi-uji-panjang")
    other = TestClient(app)
    assert other.post("/api/v1/auth/login", json={"username": "hr.kedua", "password": "sandi-uji-panjang"}).status_code == 200
    other.put(f"/api/v1/dossiers/{app_id}/hr-review", json=_review(70, "Sedang", interview=False))

    assert hr.get(f"/api/v1/dossiers/{app_id}/hr-review").json()["score"] == 90
    row = hr.get("/api/v1/hr-reviews/calibration", params={"vacancy_id": VAC}).json()["rows"][0]
    # 2 penilai, kategori seri -> kategori dari rata-rata 80; wawancara seri -> None
    assert row["hr_score"] == 80 and row["hr_category"] == "Tinggi" and row["interview"] is None
    assert row["review_count"] == 2 and row["difference"] == -20


def test_calibration_report_counts_and_summary(hr, clean_vacancy):
    pairs = [(75, 90, "Tinggi", True), (70, 85, "Tinggi", True), (60, 70, "Sedang", True), (45, 55, "Sedang", False), (30, 30, "Rendah", False)]
    for system, hr_score, cat, interview in pairs:
        app_id = _dossier(system)
        hr.put(f"/api/v1/dossiers/{app_id}/hr-review", json=_review(hr_score, cat, interview))
    _dossier(80)  # belum dinilai HR
    _dossier(None)  # belum dinilai sistem

    report = hr.get("/api/v1/hr-reviews/calibration", params={"vacancy_id": VAC}).json()
    assert len(report["rows"]) == 5 and report["not_reviewed"] == 1 and report["not_scored"] == 1
    s = report["summary"]
    assert s["pairs"] == 5 and s["tinggi_sistem"] == 0 and s["tinggi_hr"] == 2
    assert s["spearman"] == pytest.approx(1.0)
    assert s["peluang_wawancara"] == 1.0
    assert s["batas_saran"]["cocok"] == 5 and s["batas_saran"]["tinggi"] <= 70


def test_deleting_vacancy_removes_its_reviews(hr):
    app_id = _dossier(50)
    hr.put(f"/api/v1/dossiers/{app_id}/hr-review", json=_review(50, "Sedang"))
    dossier_repo.delete_for_vacancy(VAC)
    assert all(r.application_id != app_id for r in dossier_repo.list_hr_reviews())


def test_summarize_with_too_few_pairs():
    s = summarize([{"sistem": 70, "hr": 80, "kategori_hr": "Tinggi", "wawancara": True}])
    assert s["pairs"] == 1 and s["selisih_rata"] == -10 and s["spearman"] is None and s["batas_saran"] is None
    assert summarize([])["rata_sistem"] is None
    assert category(80) == "Tinggi" and category(79.9) == "Sedang" and category(49) == "Rendah"
