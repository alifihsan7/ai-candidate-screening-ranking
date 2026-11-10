"""
Integration tests for FastAPI Recruitment Screening Endpoints.
"""

from __future__ import annotations
import pytest
from starlette.testclient import TestClient

from src.api.main import app
from src.domain.schemas import VisualScoreBand


client = TestClient(app)


def test_health_check_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "SPEC-CSR-2026-RECRUIT-01" in data["compliance"]


def test_list_and_get_vacancies():
    # 1. List all
    res = client.get("/api/v1/vacancies")
    assert res.status_code == 200
    vacancies = res.json()
    assert len(vacancies) >= 4
    vac_ids = [v["vacancy_id"] for v in vacancies]
    assert "VAC-BE-01" in vac_ids
    assert "VAC-BA-02" in vac_ids

    # 2. Get single
    res_single = client.get("/api/v1/vacancies/VAC-BE-01")
    assert res_single.status_code == 200
    be_data = res_single.json()
    assert be_data["position_title"] == "Backend Developer"
    assert be_data["required_experience_months"] == 24


def test_extract_draft_from_raw_text():
    sample_text = """
    Rizky Pratama
    rizky.pratama@example.com
    081388776655
    S1 Teknik Informatika Universitas Indonesia (UI) | IPK: 3.80 | Lulus 2023
    Keahlian: Python, Golang, PostgreSQL, Docker, Redis, REST API
    """
    payload = {
        "raw_text": sample_text,
        "vacancy_id": "VAC-BE-01"
    }
    res = client.post("/api/v1/extract-draft-text", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "success"
    draft = data["draft_form"]
    assert draft["email_address"] == "rizky.pratama@example.com"
    assert "Universitas Indonesia" in draft["educations"][0]["institution_name"]
    assert draft["educations"][0]["gpa"] == 3.80
    assert "Golang" in draft["skills"]


def test_submit_candidate_form_and_scoring_evaluation():
    candidate_submission = {
        "application_id": "APP-TEST-SUBMIT-001",
        "vacancy_id": "VAC-BE-01",
        "full_name": "Rizky Pratama",
        "email_address": "rizky.pratama@example.com",
        "phone_number": "081388776655",
        "birth_date": "1998-07-20",
        "gender": "Laki-laki",
        "religion": "Islam",
        "is_fresh_graduate": False,
        "educations": [
            {
                "institution_name": "Universitas Indonesia",
                "degree_level": "D4/S1",
                "major": "Teknik Informatika",
                "gpa": 3.80,
                "graduation_year": 2022
            }
        ],
        "experiences": [
            {
                "company_name": "PT Solusi Cloud Nusantara",
                "job_title": "Backend Software Engineer",
                "duration_months": 30,
                "job_scope_description": "Mengembangkan microservices REST API dengan Golang, PostgreSQL, Redis, dan Docker."
            }
        ],
        "skills": ["Golang", "Python", "PostgreSQL", "Docker", "REST API", "Git", "Redis", "Microservices"],
        "languages": [
            {
                "test_type": "TOEFL ITP",
                "score": 570.0
            }
        ],
        "preference": {
            "expected_salary": 14_000_000,
            "current_domicile": "Jakarta Selatan",
            "willing_to_relocate": True
        }
    }

    res = client.post("/api/v1/candidates/submit", json=candidate_submission)
    assert res.status_code == 200
    dossier = res.json()

    assert dossier["application_id"] == "APP-TEST-SUBMIT-001"
    assert dossier["final_score"] >= 80
    assert dossier["visual_band"] == VisualScoreBand.TINGGI.value
    assert len(dossier["kelebihan"]) >= 1

    # Verifikasi bahwa respon dossier sama sekali tidak membocorkan PII (nama, agama, gender, kontak)
    for pii_key in ["full_name", "email_address", "phone_number", "gender", "religion", "birth_date"]:
        assert pii_key not in dossier

    # Verifikasi HR endpoint dapat mengakses PII terisolasi (kontak resmi saja, tanpa atribut demografis)
    res_hr = client.get("/api/v1/hr/contact/APP-TEST-SUBMIT-001")
    assert res_hr.status_code == 200
    hr_pii = res_hr.json()
    assert hr_pii["candidate_id"] == "APP-TEST-SUBMIT-001"
    assert hr_pii["full_name"] == "Rizky Pratama"
    assert hr_pii["email_address"] == "rizky.pratama@example.com"
    assert hr_pii["phone_number"] == "081388776655"
    assert "gender" not in hr_pii
    assert "religion" not in hr_pii
    assert "birth_date" not in hr_pii


def test_submit_multi_position_program_with_85_percent_fallback():
    program_submission = {
        "candidate_form": {
            "application_id": "APP-MT-MULTI-002",
            "vacancy_id": "VAC-MT-IT-04",
            "full_name": "Amalia Zahra",
            "email_address": "amalia@example.com",
            "phone_number": "081122334455",
            "is_fresh_graduate": True,
            "educations": [
                {
                    "institution_name": "Institut Teknologi Bandung",
                    "degree_level": "D4/S1",
                    "major": "Teknik Informatika",
                    "gpa": 3.85,
                    "graduation_year": 2024
                }
            ],
            "skills": ["Python", "SQL", "Problem Solving", "Leadership", "Communication"],
            "preference": {
                "expected_salary": 10_000_000,
                "current_domicile": "Bandung",
                "willing_to_relocate": True
            },
            "priority_choice": 1
        },
        "position_ids": ["VAC-MT-IT-04", "VAC-MT-BIZ-05"],
        "evaluate_all_ai": False  # Meminta opsi 2 memakai fallback 85%
    }

    res = client.post("/api/v1/candidates/submit-multi", json=program_submission)
    assert res.status_code == 200
    multi_dossier = res.json()

    assert multi_dossier["application_id"] == "APP-MT-MULTI-002"
    assert len(multi_dossier["ranked_options"]) == 2

    p1 = multi_dossier["ranked_options"][0]
    p2 = multi_dossier["ranked_options"][1]

    assert p1["priority_level"] == 1
    assert p1["is_fallback_score"] is False

    assert p2["priority_level"] == 2
    assert p2["is_fallback_score"] is True
    # Aturan Fallback 85%: round(0.85 * p1_score)
    expected_p2_score = round(0.85 * p1["score"])
    assert p2["score"] == expected_p2_score


def test_list_dossiers_leaderboard():
    res = client.get("/api/v1/dossiers")
    assert res.status_code == 200
    dossiers = res.json()
    assert len(dossiers) >= 1

    # Leaderboard wajib sorted descending by final_score
    scores = [d["final_score"] for d in dossiers]
    assert scores == sorted(scores, reverse=True)
