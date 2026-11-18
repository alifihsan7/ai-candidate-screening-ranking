"""Uji menu admin lowongan (Rule Screening Bagian 2-4)."""

from __future__ import annotations

from starlette.testclient import TestClient

from auth_helpers import ensure_user, login_as_hr, login_as_applicant
from src.api.main import app

ADMIN = ("admin.uji", "sandi-admin-panjang")


def admin_client() -> TestClient:
    ensure_user(*ADMIN, role="admin")
    client = TestClient(app)
    assert client.post("/api/v1/auth/login", json={"username": ADMIN[0], "password": ADMIN[1]}).status_code == 200
    return client


def vacancy(**overrides) -> dict:
    data = {
        "vacancy_id": "",
        "position_title": "QA Engineer",
        "required_education_level": "D4/S1",
        "minimum_gpa": 3.0,
        "recommended_majors": ["Teknik Informatika"],
        "required_experience_months": 12,
        "key_competencies": ["Selenium", "SQL"],
        "key_qualifications": ["Menulis rencana uji"],
        "work_location": "Bandung",
        "work_model": "HYBRID",
        "salary_bracket_min": 8_000_000,
        "salary_bracket_max": 12_000_000,
        "weights": {"weight_skills": 0.5, "weight_experience": 0.3, "weight_education": 0.1, "weight_preference": 0.1},
        "campus_tiers": {"tier_1_institutions": ["Institut Teknologi Bandung"]},
    }
    data.update(overrides)
    return data


def test_admin_endpoints_need_admin_role():
    anon = TestClient(app)
    assert anon.get("/api/v1/admin/vacancies").status_code == 401
    assert anon.put("/api/v1/admin/vacancies/VAC-BE-01/campus-tiers", json={}).status_code == 401
    hr = TestClient(app)
    login_as_hr(hr)
    # Rule 4.3: HR boleh melihat lowongan, tetapi bobot dan persyaratan hanya admin
    assert hr.get("/api/v1/admin/vacancies").status_code == 200
    assert hr.post("/api/v1/admin/vacancies", json=vacancy()).status_code == 403
    assert hr.put("/api/v1/admin/vacancies/VAC-BE-01", json=vacancy()).status_code == 403
    assert hr.get("/api/v1/admin/campuses").status_code == 403


def test_hr_sets_campus_tiers_only():
    admin = admin_client()
    vid = admin.post("/api/v1/admin/vacancies", json=vacancy()).json()["vacancy"]["vacancy_id"]
    hr = TestClient(app)
    login_as_hr(hr)
    res = hr.put(
        f"/api/v1/admin/vacancies/{vid}/campus-tiers",
        json={
            "tier_1_institutions": ["Universitas Indonesia", " Universitas Indonesia ", ""],
            "tier_2_institutions": ["Universitas Telkom"],
            # Kolom lain diabaikan: endpoint ini hanya mengubah tier
            "weights": {"weight_skills": 1.0},
        },
    )
    assert res.status_code == 200, res.text
    saved = res.json()["vacancy"]
    assert saved["campus_tiers"]["tier_1_institutions"] == ["Universitas Indonesia"]
    assert saved["campus_tiers"]["tier_2_institutions"] == ["Universitas Telkom"]
    assert saved["campus_tiers"]["tier_3_institutions"] == []
    assert saved["weights"]["weight_skills"] == 0.5
    assert saved["key_competencies"] == ["Selenium", "SQL"]


def test_hr_cannot_set_tiers_on_program_vacancy_or_missing_one():
    hr = TestClient(app)
    login_as_hr(hr)
    assert hr.put("/api/v1/admin/vacancies/VAC-MT-IT-04/campus-tiers", json={}).status_code == 422
    assert hr.put("/api/v1/admin/vacancies/TIDAK-ADA/campus-tiers", json={}).status_code == 404


def test_tier_change_by_hr_marks_scores_stale():
    admin = admin_client()
    vid = admin.post("/api/v1/admin/vacancies", json=vacancy()).json()["vacancy"]["vacancy_id"]
    applicant = TestClient(app)
    login_as_applicant(applicant)
    form = {
        "vacancy_id": vid,
        "full_name": "Kandidat Uji Tier",
        "educations": [{"institution_name": "Universitas Indonesia", "degree_level": "D4/S1", "major": "Teknik Informatika", "gpa": 3.4, "graduation_year": 2021}],
        "skills": ["SQL"],
        "preference": {"expected_salary": 10_000_000, "current_domicile": "Bandung"},
    }
    app_id = applicant.post("/api/v1/candidates/submit", json=form).json()["application_id"]
    hr = TestClient(app)
    login_as_hr(hr)
    tiers = {"tier_1_institutions": ["Universitas Indonesia"]}
    first = hr.put(f"/api/v1/admin/vacancies/{vid}/campus-tiers", json=tiers).json()
    assert first["marked_stale"] == 1
    assert hr.get(f"/api/v1/dossiers/{app_id}").json()["is_stale"] is True
    # Isi tier yang sama tidak menandai ulang
    assert hr.put(f"/api/v1/admin/vacancies/{vid}/campus-tiers", json=tiers).json()["marked_stale"] == 0
    assert hr.post(f"/api/v1/admin/vacancies/{vid}/reassess-all").json()["reassessed"] == 1


def test_create_vacancy_with_generated_id_and_list_it():
    client = admin_client()
    res = client.post("/api/v1/admin/vacancies", json=vacancy())
    assert res.status_code == 201, res.text
    vid = res.json()["vacancy"]["vacancy_id"]
    assert vid.startswith("VAC-")
    assert res.json()["warnings"] == []

    listed = {v["vacancy"]["vacancy_id"]: v for v in client.get("/api/v1/admin/vacancies").json()}
    assert listed[vid]["vacancy"]["weights"]["weight_skills"] == 0.5
    assert listed[vid]["application_count"] == 0
    # Lowongan baru langsung tampil ke pelamar
    assert vid in [v["vacancy_id"] for v in TestClient(app).get("/api/v1/vacancies").json()]


def test_weights_must_total_100_percent():
    client = admin_client()
    bad = vacancy(weights={"weight_skills": 0.5, "weight_experience": 0.3, "weight_education": 0.1, "weight_preference": 0.2})
    res = client.post("/api/v1/admin/vacancies", json=bad)
    assert res.status_code == 422
    assert "100%" in res.text


def test_invalid_salary_range_and_duplicate_id_rejected():
    client = admin_client()
    assert client.post("/api/v1/admin/vacancies", json=vacancy(salary_bracket_min=20_000_000)).status_code == 422
    assert client.post("/api/v1/admin/vacancies", json=vacancy(vacancy_id="VAC-BE-01")).status_code == 409
    assert client.post("/api/v1/admin/vacancies", json=vacancy(vacancy_id="id dengan spasi")).status_code == 422


def test_program_vacancy_requires_program_id():
    client = admin_client()
    assert client.post("/api/v1/admin/vacancies", json=vacancy(is_program_vacancy=True)).status_code == 422
    ok = client.post("/api/v1/admin/vacancies", json=vacancy(is_program_vacancy=True, program_id="PRG-UJI"))
    assert ok.status_code == 201


def test_bias_words_produce_warnings_but_still_save():
    client = admin_client()
    res = client.post(
        "/api/v1/admin/vacancies",
        json=vacancy(key_qualifications=["Pria, maksimal 27 tahun", "Belum menikah", "Berpenampilan menarik"]),
    )
    assert res.status_code == 201
    joined = " ".join(res.json()["warnings"])
    for label in ("usia", "jenis kelamin", "status pernikahan", "penampilan"):
        assert label in joined


def test_closed_vacancy_hidden_from_applicants_and_rejects_submissions():
    client = admin_client()
    vid = client.post("/api/v1/admin/vacancies", json=vacancy()).json()["vacancy"]["vacancy_id"]
    res = client.put(f"/api/v1/admin/vacancies/{vid}", json=vacancy(is_open=False))
    assert res.status_code == 200 and res.json()["vacancy"]["is_open"] is False

    public = TestClient(app)
    assert vid not in [v["vacancy_id"] for v in public.get("/api/v1/vacancies").json()]
    assert public.get(f"/api/v1/vacancies/{vid}").status_code == 404
    form = {
        "application_id": "APP-TUTUP-01",
        "vacancy_id": vid,
        "educations": [{"institution_name": "Politeknik Contoh", "degree_level": "D4/S1", "major": "Informatika", "gpa": 3.2, "graduation_year": 2022}],
        "skills": ["SQL"],
        "preference": {"expected_salary": 9_000_000, "current_domicile": "Bandung"},
    }
    login_as_applicant(public)
    assert public.post("/api/v1/candidates/submit", json=form).status_code == 404
    # Admin tetap melihat lowongan yang ditutup
    assert vid in [v["vacancy"]["vacancy_id"] for v in client.get("/api/v1/admin/vacancies").json()]


def test_changing_requirements_marks_scores_stale_until_reassessed():
    client = admin_client()
    vid = client.post("/api/v1/admin/vacancies", json=vacancy()).json()["vacancy"]["vacancy_id"]
    form = {
        "application_id": "APP-USANG-01",
        "vacancy_id": vid,
        "full_name": "Kandidat Uji Usang",
        "educations": [{"institution_name": "Politeknik Contoh", "degree_level": "D4/S1", "major": "Teknik Informatika", "gpa": 3.4, "graduation_year": 2021}],
        "skills": ["Selenium", "SQL"],
        "preference": {"expected_salary": 10_000_000, "current_domicile": "Bandung"},
    }
    applicant = TestClient(app)
    login_as_applicant(applicant)
    res = applicant.post("/api/v1/candidates/submit", json=form)
    assert res.status_code == 200
    app_id = res.json()["application_id"]

    # Status tidak dianggap perubahan persyaratan
    res = client.put(f"/api/v1/admin/vacancies/{vid}", json=vacancy(is_open=False))
    assert res.json()["marked_stale"] == 0

    res = client.put(f"/api/v1/admin/vacancies/{vid}", json=vacancy(minimum_gpa=3.5))
    assert res.json()["marked_stale"] == 1
    assert client.get(f"/api/v1/dossiers/{app_id}").json()["is_stale"] is True
    row = [v for v in client.get("/api/v1/admin/vacancies").json() if v["vacancy"]["vacancy_id"] == vid][0]
    assert row["application_count"] == 1 and row["stale_count"] == 1

    res = client.post(f"/api/v1/admin/vacancies/{vid}/reassess-all")
    assert res.status_code == 200 and res.json()["reassessed"] == 1
    assert client.get(f"/api/v1/dossiers/{app_id}").json()["is_stale"] is False
