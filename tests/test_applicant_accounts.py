"""Uji akun pelamar: daftar, masuk, lamaran sendiri, dan pemisahan dari akun HR."""

from __future__ import annotations

import pytest
from starlette.testclient import TestClient

from auth_helpers import login_as_hr
from src.api.main import app
from src.applicants.routes import CONSENT_VERSION
from src.applicants.store import applicant_store
from test_auth import FORM

PASSWORD = "SandiPelamar8"
CONSENT = {"consent": True, "consent_version": CONSENT_VERSION}


def _register(client: TestClient, email: str, name: str = "Pelamar Uji"):
    return client.post("/api/v1/applicant/register", json={"full_name": name, "email": email, "password": PASSWORD, **CONSENT})


def test_register_logs_in_and_me_works():
    client = TestClient(app)
    res = _register(client, "daftar@contoh.test")
    assert res.status_code == 201
    me = client.get("/api/v1/applicant/me")
    assert me.status_code == 200 and me.json()["applicant"]["display_name"] == "Pelamar Uji"


def test_register_rejects_short_password_and_duplicate_email():
    client = TestClient(app)
    short = client.post(
        "/api/v1/applicant/register", json={"full_name": "A", "email": "pendek@contoh.test", "password": "pendek", **CONSENT}
    )
    assert short.status_code == 422
    assert _register(client, "ganda@contoh.test").status_code == 201
    again = _register(TestClient(app), "GANDA@contoh.test")
    assert again.status_code == 409


def test_login_wrong_password_and_throttle():
    _register(TestClient(app), "masuk@contoh.test")
    client = TestClient(app)
    for _ in range(5):
        bad = client.post("/api/v1/applicant/login", json={"email": "masuk@contoh.test", "password": "salah"})
        assert bad.status_code == 401
    assert client.post("/api/v1/applicant/login", json={"email": "masuk@contoh.test", "password": PASSWORD}).status_code == 429


def test_login_and_logout():
    _register(TestClient(app), "keluar@contoh.test")
    client = TestClient(app)
    ok = client.post("/api/v1/applicant/login", json={"email": "Keluar@Contoh.test", "password": PASSWORD})
    assert ok.status_code == 200
    client.post("/api/v1/applicant/logout")
    assert client.get("/api/v1/applicant/me").status_code == 401


def test_my_applications_lists_only_own_without_scores():
    mine, other = TestClient(app), TestClient(app)
    _register(mine, "milik@contoh.test")
    _register(other, "lain@contoh.test")
    assert mine.post("/api/v1/candidates/submit", json=FORM).status_code == 200
    assert other.post("/api/v1/candidates/submit", json={**FORM, "vacancy_id": "VAC-BA-02"}).status_code == 200

    own = mine.get("/api/v1/applicant/applications")
    assert own.status_code == 200
    items = own.json()
    assert len(items) == 1
    assert set(items[0]) == {"application_id", "position_title", "stage", "status_label"}
    assert items[0]["position_title"] == "Backend Developer"
    theirs = other.get("/api/v1/applicant/applications").json()
    assert [i["position_title"] for i in theirs] == ["Business Analyst"]


def test_applications_require_applicant_login():
    assert TestClient(app).get("/api/v1/applicant/applications").status_code == 401


def test_applicant_session_is_not_hr_session():
    client = TestClient(app)
    _register(client, "bukanhr@contoh.test")
    assert client.get("/api/v1/dossiers").status_code == 401
    assert client.get("/api/v1/auth/me").status_code == 401


def test_hr_session_is_not_applicant_session():
    client = TestClient(app)
    login_as_hr(client)
    assert client.get("/api/v1/applicant/me").status_code == 401


def test_cross_site_register_is_rejected():
    res = TestClient(app).post(
        "/api/v1/applicant/register",
        json={"full_name": "X", "email": "silang@contoh.test", "password": PASSWORD},
        headers={"origin": "https://situs-lain.test"},
    )
    assert res.status_code == 403


def test_cross_site_submit_is_rejected():
    client = TestClient(app)
    _register(client, "silangkirim@contoh.test")
    res = client.post("/api/v1/candidates/submit", json=FORM, headers={"origin": "https://situs-lain.test"})
    assert res.status_code == 403


@pytest.mark.parametrize(
    "password,missing",
    [
        ("Abc1234", "minimal 8 karakter"),
        ("abcdefg1", "huruf besar dan huruf kecil"),
        ("ABCDEFG1", "huruf besar dan huruf kecil"),
        ("Abcdefgh", "ada angka"),
    ],
)
def test_register_password_rules(password, missing):
    res = TestClient(app).post(
        "/api/v1/applicant/register",
        json={"full_name": "Pelamar", "email": f"aturan.{password}@contoh.test", "password": password, **CONSENT},
    )
    assert res.status_code == 422
    assert missing in res.json()["detail"]


def test_register_accepts_password_meeting_all_rules_and_rejects_blank_name():
    ok = TestClient(app).post(
        "/api/v1/applicant/register", json={"full_name": "Pelamar", "email": "lolos@contoh.test", "password": "Abcdefg1", **CONSENT}
    )
    assert ok.status_code == 201
    blank = TestClient(app).post(
        "/api/v1/applicant/register", json={"full_name": "   ", "email": "kosong@contoh.test", "password": "Abcdefg1", **CONSENT}
    )
    assert blank.status_code == 422


def test_register_requires_consent_and_records_it():
    base = {"full_name": "Pelamar", "email": "setuju@contoh.test", "password": "Abcdefg1"}
    no = TestClient(app).post("/api/v1/applicant/register", json=base)
    assert no.status_code == 422 and "persetujuan" in no.json()["detail"]
    old = TestClient(app).post("/api/v1/applicant/register", json={**base, "consent": True, "consent_version": "lama"})
    assert old.status_code == 409
    ok = TestClient(app).post("/api/v1/applicant/register", json={**base, **CONSENT})
    assert ok.status_code == 201
    assert CONSENT_VERSION in [v for v, _ in applicant_store.consents.values()]
