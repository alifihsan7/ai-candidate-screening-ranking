"""
Unit tests for Ingestion Parser and Anti-Bias Sanitization Gate.
"""

from __future__ import annotations
import pytest

from src.ingestion.extractor import (
    parse_cv_text_to_draft_form,
)
from src.ingestion.sanitizer import (
    sanitize_and_isolate_pii,
)
from src.domain.schemas import (
    CandidateFormSubmission,
    QuarantinedPersonalInfo,
)


SAMPLE_RAW_CV_TEXT = """
FACHRI RAMADHAN
fachri.ramadhan@example.com | 081298765432
Jakarta, Indonesia

RINGKASAN
Backend Software Engineer dengan pengalaman 3 tahun mengembangkan sistem API berkinerja tinggi.

PENDIDIKAN
Institut Teknologi Bandung (ITB)
S1 Teknik Informatika | IPK: 3.72 | Lulus: 2022

KEAHLIAN TEKNIS
Python, Golang, PostgreSQL, Docker, Redis, REST API, Git, Microservices

PENGALAMAN KERJA
PT Digital Solusi Nusantara - Backend Engineer (2022 - Sekarang)
- Membangun microservices REST API dengan Golang dan PostgreSQL.
- Mengoptimalkan latency query database dan caching Redis.

SERTIFIKASI BAHASA
TOEFL ITP: 580 (2023)
"""


def test_parse_cv_text_to_draft_form():
    """Parser mengekstrak kontak, edukasi, skills, dan bahasa ke dalam draft formulir digital."""
    draft = parse_cv_text_to_draft_form(SAMPLE_RAW_CV_TEXT, application_id="APP-TEST-001", vacancy_id="VAC-ENG-01")

    assert draft["application_id"] == "APP-TEST-001"
    assert draft["email_address"] == "fachri.ramadhan@example.com"
    assert "081298765432" in draft["phone_number"]
    assert draft["educations"][0]["institution_name"] == "Institut Teknologi Bandung"
    assert draft["educations"][0]["gpa"] == 3.72
    assert "Golang" in draft["skills"]
    assert "PostgreSQL" in draft["skills"]
    assert len(draft["languages"]) == 1
    assert draft["languages"][0]["score"] == 580.0


def test_sanitize_and_isolate_pii_strict_quarantine():
    """Sanitizer memisahkan data pribadi (PII) dari payload kualifikasi evaluasi AI."""
    draft = parse_cv_text_to_draft_form(SAMPLE_RAW_CV_TEXT, application_id="APP-TEST-001", vacancy_id="VAC-ENG-01")

    # Tambahkan atribut terlarang yang mungkin diisi kandidat
    draft["gender"] = "Laki-laki"
    draft["birth_date"] = "1999-05-12"
    draft["religion"] = "Islam"
    draft["social_media_links"] = ["https://linkedin.com/in/fachri"]

    quarantined, clean_submission = sanitize_and_isolate_pii(draft)

    # 1. Quarantined info memuat identitas lengkap untuk kontak HR
    assert isinstance(quarantined, QuarantinedPersonalInfo)
    assert quarantined.candidate_id == "APP-TEST-001"
    assert quarantined.email_address == "fachri.ramadhan@example.com"
    assert quarantined.gender == "Laki-laki"
    assert quarantined.religion == "Islam"

    # 2. Clean submission memuat data form valid untuk AI tanpa atribut terlarang
    assert isinstance(clean_submission, CandidateFormSubmission)
    assert clean_submission.application_id == "APP-TEST-001"
    clean_dict = clean_submission.model_dump()
    for forbidden in ["full_name", "phone_number", "email_address", "gender", "religion", "birth_date", "social_media_links"]:
        assert forbidden not in clean_dict

    # 3. Kualifikasi murni tetap utuh
    assert len(clean_submission.skills) >= 5
    assert clean_submission.educations[0].gpa == 3.72
