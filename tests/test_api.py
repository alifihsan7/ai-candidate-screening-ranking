"""
Integration tests for FastAPI Recruitment Screening Endpoints.
"""

from __future__ import annotations
import pytest
from starlette.testclient import TestClient

from auth_helpers import login_as_hr, login_as_applicant
from src.api.main import app
from src.domain.schemas import VisualScoreBand


client = TestClient(app)
login_as_hr(client)
login_as_applicant(client)


def test_health_check_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"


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
    receipt = res.json()
    # Pelamar hanya menerima tanda terima; ID lamaran dibuat server
    assert set(receipt) == {"application_id", "vacancy_id", "evaluation_stage", "message"}
    assert receipt["application_id"] != "APP-TEST-SUBMIT-001"
    app_id = receipt["application_id"]
    res = client.get(f"/api/v1/dossiers/{app_id}")
    assert res.status_code == 200
    dossier = res.json()

    # Penilaian selalu oleh Jev (di uji: Jev tiruan); skor dan kategorinya harus konsisten
    assert dossier["application_id"] == app_id
    assert dossier["scoring_engine"] == "jev" and dossier["assessment_status"] == "selesai"
    assert dossier["final_score"] is not None
    assert dossier["visual_band"] == VisualScoreBand.SEDANG.value  # Jev tiruan memberi 75
    assert len(dossier["kelebihan"]) >= 1

    # Verifikasi bahwa respon dossier sama sekali tidak membocorkan PII (nama, agama, gender, kontak)
    for pii_key in ["full_name", "email_address", "phone_number", "gender", "religion", "birth_date"]:
        assert pii_key not in dossier

    # Verifikasi HR endpoint dapat mengakses PII terisolasi (kontak resmi saja, tanpa atribut demografis)
    res_hr = client.get(f"/api/v1/hr/contact/{app_id}")
    assert res_hr.status_code == 200
    hr_pii = res_hr.json()
    assert hr_pii["candidate_id"] == app_id
    assert hr_pii["full_name"] == "Rizky Pratama"
    assert hr_pii["email_address"] == "rizky.pratama@example.com"
    assert hr_pii["phone_number"] == "081388776655"
    assert "gender" not in hr_pii
    assert "religion" not in hr_pii
    assert "birth_date" not in hr_pii


def _program_form(app_id: str) -> dict:
    return {
        "candidate_form": {
            "application_id": app_id,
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
    }


def test_submit_program_scores_all_options_and_auto_assigns_priorities():
    """Rule Bagian 7: tanpa pilihan kandidat, dua skor tertinggi jadi prioritas 1 dan 2."""
    res = client.post("/api/v1/candidates/submit-multi", json=_program_form("APP-MT-AUTO-01"))
    assert res.status_code == 200, res.text
    dossier = client.get(f"/api/v1/dossiers/{res.json()['application_id']}").json()

    options = dossier["program_options"]
    assert {o["vacancy_id"] for o in options} == {"VAC-MT-IT-04", "VAC-MT-BIZ-05"}
    assert all(not o["is_fallback_score"] for o in options)
    assert [o["priority_level"] for o in options] == [1, 2]
    assert all(o["is_auto_priority"] for o in options)
    assert options[0]["score"] >= options[1]["score"]
    assert dossier["final_score"] == options[0]["score"]
    # Breakdown 7.6: opsi utama juga mendapat 4 subskor sebagai rincian
    assert dossier["sub_scores"] is not None


def test_submit_program_with_candidate_priority_uses_first_choice_as_primary():
    payload = _program_form("APP-MT-PRIO-01")
    payload["priority_ids"] = ["VAC-MT-BIZ-05", "VAC-MT-IT-04"]
    res = client.post("/api/v1/candidates/submit-multi", json=payload)
    assert res.status_code == 200, res.text
    dossier = client.get(f"/api/v1/dossiers/{res.json()['application_id']}").json()

    first = dossier["program_options"][0]
    assert first["vacancy_id"] == "VAC-MT-BIZ-05"
    assert first["priority_level"] == 1 and first["is_auto_priority"] is False
    assert dossier["final_score"] == first["score"]
    assert dossier["vacancy_id"] == "VAC-MT-BIZ-05"
    assert dossier["applied_vacancy_id"] == "VAC-MT-IT-04"
    assert dossier["requested_priority_ids"] == ["VAC-MT-BIZ-05", "VAC-MT-IT-04"]
    # Tetap muncul saat HR memfilter lowongan yang dilamar
    listed = client.get("/api/v1/dossiers", params={"vacancy_id": "VAC-MT-IT-04"}).json()
    assert dossier["application_id"] in [d["application_id"] for d in listed]


def test_submit_program_rejects_priority_outside_program():
    payload = _program_form("APP-MT-BAD-01")
    payload["priority_ids"] = ["VAC-BE-01"]
    res = client.post("/api/v1/candidates/submit-multi", json=payload)
    assert res.status_code == 422


def test_hr_stage_change_and_reassessment_keep_stage():
    """Rule Bagian 1 poin 5 dan Bagian 6: status diubah manual oleh HR; penilaian ulang tersedia."""
    res = client.post("/api/v1/candidates/submit-multi", json=_program_form("APP-MT-STAGE-01"))
    assert res.status_code == 200
    app_id = res.json()["application_id"]

    res = client.patch(f"/api/v1/dossiers/{app_id}/stage", json={"stage": "Asesmen", "note": "Lolos seleksi berkas"})
    assert res.status_code == 200
    assert res.json()["evaluation_stage"] == "Asesmen"

    res = client.post(f"/api/v1/dossiers/{app_id}/reassess")
    assert res.status_code == 200
    assert res.json()["evaluation_stage"] == "Asesmen"

    history = client.get(f"/api/v1/dossiers/{app_id}/history").json()
    assert [(h["from_stage"], h["to_stage"], h["note"], h["changed_by"]) for h in history] == [
        ("Seleksi", "Asesmen", "Lolos seleksi berkas", "hr.uji")
    ]

    assert client.patch("/api/v1/dossiers/TIDAK-ADA/stage", json={"stage": "SPK"}).status_code == 404
    assert client.patch(f"/api/v1/dossiers/{app_id}/stage", json={"stage": "Lulus"}).status_code == 422


def test_list_dossiers_leaderboard():
    res = client.get("/api/v1/dossiers")
    assert res.status_code == 200
    dossiers = res.json()
    assert len(dossiers) >= 1

    # Leaderboard wajib sorted descending by final_score
    scores = [d["final_score"] for d in dossiers if d["final_score"] is not None]
    assert scores == sorted(scores, reverse=True)


def test_extract_draft_rejects_image_only_pdf_with_manual_fill_message():
    """Rule Bagian 1 poin 2: CV gambar/scan tidak dapat dibaca; kandidat mengisi manual."""
    import io

    import pypdf

    writer = pypdf.PdfWriter()
    writer.add_blank_page(width=595, height=842)  # halaman tanpa teks, seperti CV hasil ekspor gambar
    buf = io.BytesIO()
    writer.write(buf)

    res = client.post(
        "/api/v1/extract-draft?vacancy_id=VAC-BE-01",
        files={"file": ("cv-gambar.pdf", buf.getvalue(), "application/pdf")},
    )
    assert res.status_code == 422
    assert "isi formulir secara manual" in res.json()["detail"]


def test_application_id_from_client_is_ignored_so_nothing_is_overwritten():
    """Dua lamaran dengan application_id yang sama dari klien tidak saling menimpa."""
    form = _program_form("APP-SAMA")["candidate_form"]
    first = client.post("/api/v1/candidates/submit-multi", json={"candidate_form": {**form, "full_name": "Pelamar Pertama"}}).json()
    second = client.post("/api/v1/candidates/submit-multi", json={"candidate_form": {**form, "full_name": "Pelamar Kedua"}}).json()
    assert first["application_id"] != second["application_id"]
    assert client.get(f"/api/v1/hr/contact/{first['application_id']}").json()["full_name"] == "Pelamar Pertama"
    assert client.get(f"/api/v1/hr/contact/{second['application_id']}").json()["full_name"] == "Pelamar Kedua"

    without_id = {k: v for k, v in form.items() if k != "application_id"}
    a = client.post("/api/v1/candidates/submit-multi", json={"candidate_form": without_id}).json()
    b = client.post("/api/v1/candidates/submit-multi", json={"candidate_form": without_id}).json()
    assert a["application_id"] != b["application_id"] and "ANON" not in a["application_id"]


def test_assessment_trace_lists_jev_answers_per_question():
    res = client.post("/api/v1/candidates/submit-multi", json=_program_form("APP-MT-TRACE-01"))
    assert res.status_code == 200
    app_id = res.json()["application_id"]

    trace = client.get(f"/api/v1/dossiers/{app_id}/assessment")
    assert trace.status_code == 200, trace.text
    body = trace.json()
    assert body["assessment_id"].startswith("ASM-")
    assert body["entries"], "jejak tidak boleh kosong"
    assert {e["kind"] for e in body["entries"]} <= {"score", "choice", "noul"}

    assert client.get("/api/v1/dossiers/TIDAK-ADA/assessment").status_code == 404
