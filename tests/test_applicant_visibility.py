"""Yang tidak boleh dilihat pelamar (breakdown 1.7): bobot, tier kampus, skor, dan data Recruiter."""

from __future__ import annotations

import pytest
from starlette.testclient import TestClient

from auth_helpers import login_as_applicant, login_as_hr
from src.api.main import app

API = "/api/v1"
FORBIDDEN_VACANCY_KEYS = {"weights", "campus_tiers"}
RECRUITER_ONLY_GET = [
    "/dossiers",
    "/dossiers/APP-X",
    "/dossiers/APP-X/history",
    "/dossiers/APP-X/assessment",
    "/hr/contact/APP-X",
    "/dossiers/APP-X/form",
    "/dossiers/APP-X/form/sensitive",
    "/admin/vacancies",
]


def _applicant_client() -> TestClient:
    client = TestClient(app)
    login_as_applicant(client)
    return client


def test_public_vacancy_list_hides_scoring_internals():
    for client in (TestClient(app), _applicant_client()):
        vacancies = client.get(f"{API}/vacancies").json()
        assert vacancies
        for vacancy in vacancies:
            assert not FORBIDDEN_VACANCY_KEYS & vacancy.keys()


def test_public_vacancy_detail_hides_scoring_internals():
    client = TestClient(app)
    first = client.get(f"{API}/vacancies").json()[0]["vacancy_id"]
    detail = client.get(f"{API}/vacancies/{first}")
    assert detail.status_code == 200
    assert not FORBIDDEN_VACANCY_KEYS & detail.json().keys()


def test_recruiter_view_of_vacancies_keeps_weights_and_tiers():
    client = TestClient(app)
    login_as_hr(client)
    rows = client.get(f"{API}/admin/vacancies").json()
    assert rows and "weights" in rows[0]["vacancy"]


@pytest.mark.parametrize("path", RECRUITER_ONLY_GET)
def test_applicant_cannot_open_recruiter_endpoints(path):
    client = _applicant_client()
    assert client.get(f"{API}{path}").status_code in (401, 403)
    assert TestClient(app).get(f"{API}{path}").status_code in (401, 403)
