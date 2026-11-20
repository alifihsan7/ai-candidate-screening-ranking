"""Arsip dan hapus lowongan oleh Recruiter."""

from __future__ import annotations

from starlette.testclient import TestClient

from auth_helpers import login_as_applicant, login_as_hr
from src.api.main import app
from src.storage.repository import dossier_repo, vacancy_repo
from test_admin import vacancy


def _hr() -> TestClient:
    c = TestClient(app)
    login_as_hr(c)
    return c


def _applicant() -> TestClient:
    c = TestClient(app)
    login_as_applicant(c)
    return c


def _form(vacancy_id: str) -> dict:
    return {
        "vacancy_id": vacancy_id,
        "full_name": "Rani Sintetis",
        "email_address": "rani.sintetis@contoh.test",
        "phone_number": "081200001234",
        "is_fresh_graduate": False,
        "educations": [{"institution_name": "Universitas Contoh", "degree_level": "D4/S1", "major": "Informatika", "gpa": 3.5, "graduation_year": 2022}],
        "skills": ["Python", "SQL"],
        "preference": {"expected_salary": 8_000_000, "current_domicile": "Bandung", "willing_to_relocate": True},
    }


def _make_vacancy(hr: TestClient, title: str) -> str:
    res = hr.post("/api/v1/admin/vacancies", json=vacancy(position_title=title))
    assert res.status_code == 201, res.text
    return res.json()["vacancy"]["vacancy_id"]


def _apply(vid: str) -> str:
    res = _applicant().post("/api/v1/candidates/submit", json=_form(vid))
    assert res.status_code == 200, res.text
    return res.json()["application_id"]


def test_archive_closes_hides_blocks_edit_and_restore_keeps_it_closed():
    hr = _hr()
    vid = _make_vacancy(hr, "Arsip Uji Satu")
    app_id = _apply(vid)

    res = hr.post(f"/api/v1/admin/vacancies/{vid}/archive", json={"archived": True})
    assert res.status_code == 200 and res.json()["is_archived"] and not res.json()["is_open"]
    assert vid not in [v["vacancy_id"] for v in TestClient(app).get("/api/v1/vacancies").json()]
    assert TestClient(app).get(f"/api/v1/vacancies/{vid}").status_code == 404
    assert _applicant().post("/api/v1/candidates/submit", json=_form(vid)).status_code == 404
    assert dossier_repo.get_dossier(app_id) is not None  # data kandidat tetap tersimpan
    listed = {r["vacancy"]["vacancy_id"]: r for r in hr.get("/api/v1/admin/vacancies").json()}
    assert listed[vid]["vacancy"]["is_archived"] and listed[vid]["application_count"] == 1

    assert hr.put(f"/api/v1/admin/vacancies/{vid}", json=vacancy(position_title="Arsip Uji Satu")).status_code == 409

    res = hr.post(f"/api/v1/admin/vacancies/{vid}/archive", json={"archived": False})
    assert res.status_code == 200 and not res.json()["is_archived"] and not res.json()["is_open"]
    assert hr.put(f"/api/v1/admin/vacancies/{vid}", json=vacancy(position_title="Arsip Uji Satu")).status_code == 200


def test_delete_needs_exact_title_then_removes_vacancy_applications_and_cv_but_not_others():
    hr = _hr()
    keep = _make_vacancy(hr, "Tetap Ada Uji")
    gone = _make_vacancy(hr, "Hapus Uji Dua")
    keep_app, gone_app = _apply(keep), _apply(gone)

    bad = hr.delete(f"/api/v1/admin/vacancies/{gone}", params={"confirm_title": "hapus uji"})
    assert bad.status_code == 422
    assert dossier_repo.get_dossier(gone_app) is not None

    ok = hr.delete(f"/api/v1/admin/vacancies/{gone}", params={"confirm_title": "Hapus Uji Dua"})
    assert ok.status_code == 200, ok.text
    assert ok.json() == {"vacancy_id": gone, "applications_deleted": 1}
    assert dossier_repo.get_dossier(gone_app) is None
    assert dossier_repo.get_submission(gone_app) is None
    assert dossier_repo.get_quarantined_pii(gone_app) is None
    assert gone not in [r["vacancy"]["vacancy_id"] for r in hr.get("/api/v1/admin/vacancies").json()]
    assert dossier_repo.get_dossier(keep_app) is not None
    assert hr.delete(f"/api/v1/admin/vacancies/{gone}", params={"confirm_title": "Hapus Uji Dua"}).status_code == 404


def test_vacancy_without_applications_can_be_deleted_and_requires_login():
    hr = _hr()
    vid = _make_vacancy(hr, "Kosong Uji Tiga")
    anon = TestClient(app)
    assert anon.delete(f"/api/v1/admin/vacancies/{vid}", params={"confirm_title": "Kosong Uji Tiga"}).status_code == 401
    assert anon.post(f"/api/v1/admin/vacancies/{vid}/archive", json={"archived": True}).status_code == 401
    res = hr.delete(f"/api/v1/admin/vacancies/{vid}", params={"confirm_title": "Kosong Uji Tiga"})
    assert res.status_code == 200 and res.json()["applications_deleted"] == 0


def test_program_vacancy_with_applications_cannot_be_deleted_only_archived():
    hr = _hr()
    original = vacancy_repo.get_by_id("VAC-MT-IT-04")
    form = {
        "candidate_form": {**_form("VAC-MT-IT-04"), "is_fresh_graduate": True},
        "priority_ids": [],
    }
    res = _applicant().post("/api/v1/candidates/submit-multi", json=form)
    assert res.status_code == 200, res.text
    title = next(v["vacancy"]["position_title"] for v in hr.get("/api/v1/admin/vacancies").json() if v["vacancy"]["vacancy_id"] == "VAC-MT-IT-04")
    blocked = hr.delete("/api/v1/admin/vacancies/VAC-MT-IT-04", params={"confirm_title": title})
    assert blocked.status_code == 409
    assert hr.post("/api/v1/admin/vacancies/VAC-MT-IT-04/archive", json={"archived": True}).status_code == 200
    assert dossier_repo.list_dossiers_by_vacancy("VAC-MT-IT-04")  # data kandidat tetap ada
    vacancy_repo.save(original)  # kembalikan lowongan bawaan untuk uji lain
