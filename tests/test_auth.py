"""Uji login HR/admin dan perlindungan endpoint HR."""

from __future__ import annotations

import pytest
from starlette.testclient import TestClient

from auth_helpers import TEST_HR_PASSWORD, TEST_HR_USERNAME, ensure_user, login_as_applicant, login_as_hr
from src.api.main import app
from src.auth.passwords import hash_password, verify_password
from src.auth.store import auth_store

HR_ENDPOINTS = [
    ("GET", "/api/v1/dossiers"),
    ("GET", "/api/v1/dossiers/APP-X"),
    ("GET", "/api/v1/hr/contact/APP-X"),
    ("POST", "/api/v1/dossiers/APP-X/reassess"),
    ("PATCH", "/api/v1/dossiers/APP-X/stage"),
]

FORM = {
    "application_id": "APP-AUTH-01",
    "vacancy_id": "VAC-BE-01",
    "full_name": "Kandidat Uji Login",
    "email_address": "login@contoh.test",
    "phone_number": "080000000002",
    "educations": [{"institution_name": "Politeknik Contoh", "degree_level": "D4/S1", "major": "Informatika", "gpa": 3.3, "graduation_year": 2021}],
    "skills": ["Go"],
    "preference": {"expected_salary": 9_000_000, "current_domicile": "Bandung"},
}


@pytest.mark.parametrize("method,path", HR_ENDPOINTS)
def test_hr_endpoints_require_login(method, path):
    res = TestClient(app).request(method, path, json={"stage": "Asesmen"})
    assert res.status_code == 401


APPLY_ENDPOINTS = [
    ("/api/v1/candidates/submit", FORM),
    ("/api/v1/candidates/submit-multi", {"candidate_form": FORM}),
    ("/api/v1/extract-draft-text", {"raw_text": "CV", "vacancy_id": "VAC-BE-01"}),
]


def test_vacancies_stay_public_but_applying_needs_an_applicant_account():
    client = TestClient(app)
    assert client.get("/api/v1/vacancies").status_code == 200
    for path, body in APPLY_ENDPOINTS:
        assert client.post(path, json=body).status_code == 401, path
    assert client.post("/api/v1/extract-draft", files={"file": ("cv.txt", b"CV", "text/plain")}).status_code == 401
    login_as_applicant(client)
    assert client.post("/api/v1/candidates/submit", json=FORM).status_code == 200


def test_hr_account_cannot_apply():
    client = TestClient(app)
    login_as_hr(client)
    assert client.post("/api/v1/candidates/submit", json=FORM).status_code == 401


def test_login_me_logout_and_cookie_flags():
    client = TestClient(app)
    login_as_hr(client)
    cookie = client.cookies.jar
    set_cookie = [c for c in cookie if c.name == "cs_session"][0]
    assert set_cookie.has_nonstandard_attr("HttpOnly")

    me = client.get("/api/v1/auth/me")
    assert me.status_code == 200 and me.json()["user"]["role"] == "hr"
    assert client.get("/api/v1/dossiers").status_code == 200

    assert client.post("/api/v1/auth/logout").status_code == 200
    assert client.get("/api/v1/auth/me").status_code == 401
    assert client.get("/api/v1/dossiers").status_code == 401


def test_set_cookie_header_is_httponly_and_lax():
    ensure_user()
    res = TestClient(app).post(
        "/api/v1/auth/login", json={"username": TEST_HR_USERNAME, "password": TEST_HR_PASSWORD}
    )
    header = res.headers["set-cookie"].lower()
    assert "httponly" in header and "samesite=lax" in header


def test_wrong_password_and_unknown_user_fail_then_lockout():
    ensure_user("hr.kunci", "sandi-benar-panjang")
    client = TestClient(app)
    assert client.post("/api/v1/auth/login", json={"username": "tidak.ada", "password": "x"}).status_code == 401
    for _ in range(5):
        assert client.post("/api/v1/auth/login", json={"username": "hr.kunci", "password": "salah"}).status_code == 401
    # Setelah 5 kegagalan, sandi benar pun ditolak sementara
    res = client.post("/api/v1/auth/login", json={"username": "hr.kunci", "password": "sandi-benar-panjang"})
    assert res.status_code == 429


def test_cross_origin_change_is_rejected():
    client = TestClient(app)
    login_as_hr(client)
    login_as_applicant(client)
    app_id = client.post("/api/v1/candidates/submit", json=FORM).json()["application_id"]
    res = client.patch(
        f"/api/v1/dossiers/{app_id}/stage",
        json={"stage": "Asesmen"},
        headers={"Origin": "https://situs-lain.example"},
    )
    assert res.status_code == 403
    ok = client.patch(f"/api/v1/dossiers/{app_id}/stage", json={"stage": "Asesmen"}, headers={"Origin": "http://testserver"})
    assert ok.status_code == 200


def test_contact_access_is_logged():
    client = TestClient(app)
    login_as_hr(client)
    login_as_applicant(client)
    app_id = client.post("/api/v1/candidates/submit", json=FORM).json()["application_id"]
    before = len(auth_store.contact_log)
    res = client.get(f"/api/v1/hr/contact/{app_id}")
    assert res.status_code == 200 and res.json()["full_name"] == "Kandidat Uji Login"
    assert auth_store.contact_log[before:] == [(app_id, auth_store.get_by_username(TEST_HR_USERNAME).id, "kontak")]


def test_application_form_shows_submission_with_contact_and_logs_access():
    client = TestClient(app)
    login_as_hr(client)
    login_as_applicant(client)
    form = {**FORM, "birth_date": "1999-01-02", "gender": "Perempuan", "religion": "Islam"}
    app_id = client.post("/api/v1/candidates/submit", json=form).json()["application_id"]
    hr_id = auth_store.get_by_username(TEST_HR_USERNAME).id
    before = len(auth_store.contact_log)

    res = client.get(f"/api/v1/dossiers/{app_id}/form")
    assert res.status_code == 200
    body = res.json()
    assert body["skills"] == ["Go"] and body["educations"][0]["institution_name"] == "Politeknik Contoh"
    assert body["contact"]["full_name"] == "Kandidat Uji Login" and body["contact"]["email_address"] == "login@contoh.test"
    assert not {"birth_date", "gender", "religion"} & body.keys()
    assert not {"birth_date", "gender", "religion"} & body["contact"].keys()

    sensitive = client.get(f"/api/v1/dossiers/{app_id}/form/sensitive")
    assert sensitive.status_code == 200
    assert sensitive.json() == {"birth_date": "1999-01-02", "gender": "Perempuan", "religion": "Islam"}
    assert auth_store.contact_log[before:] == [(app_id, hr_id, "kontak"), (app_id, hr_id, "sensitif")]

    assert client.get("/api/v1/dossiers/TIDAK-ADA/form").status_code == 404
    assert client.get("/api/v1/dossiers/TIDAK-ADA/form/sensitive").status_code == 404


def test_application_form_requires_hr_login():
    anonymous = TestClient(app)
    applicant = TestClient(app)
    login_as_applicant(applicant)
    for client in (anonymous, applicant):
        assert client.get("/api/v1/dossiers/APP-X/form").status_code in (401, 403)
        assert client.get("/api/v1/dossiers/APP-X/form/sensitive").status_code in (401, 403)


def test_password_reset_ends_existing_sessions():
    ensure_user("hr.reset", "sandi-lama-panjang")
    client = TestClient(app)
    client.post("/api/v1/auth/login", json={"username": "hr.reset", "password": "sandi-lama-panjang"})
    assert client.get("/api/v1/auth/me").status_code == 200
    assert auth_store.set_password("hr.reset", hash_password("sandi-baru-panjang"))
    assert client.get("/api/v1/auth/me").status_code == 401


def test_password_hash_roundtrip():
    stored = hash_password("rahasia-panjang-sekali")
    assert "rahasia" not in stored and stored.startswith("scrypt$")
    assert verify_password("rahasia-panjang-sekali", stored)
    assert not verify_password("rahasia-panjang-sekal", stored)
    assert not verify_password("apa saja", "format-rusak")
