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
    # Kolom yang tidak ada di CV dilengkapi kandidat sebelum submit
    draft["preference"]["expected_salary"] = 12_000_000.0
    draft["preference"]["current_domicile"] = "Bandung"
    # Rentang tahun saja tidak membuktikan bulan; kandidat melengkapi durasi.
    assert draft["experiences"][0]["duration_months"] is None
    draft["experiences"][0]["duration_months"] = 36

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


def test_parse_cv_extracts_degree_major_and_graduation_year():
    draft = parse_cv_text_to_draft_form(SAMPLE_RAW_CV_TEXT)
    edu = draft["educations"][0]
    assert edu["degree_level"] == "D4/S1"
    assert edu["major"] == "Teknik Informatika"
    assert edu["graduation_year"] == 2022
    assert "educations.0.gpa" in draft["autofilled_fields"]


def test_parse_cv_never_fabricates_missing_fields():
    """G-02: kolom yang tidak ditemukan di CV harus kosong, bukan nilai karangan."""
    draft = parse_cv_text_to_draft_form("Halo, saya tertarik melamar.\nTerima kasih.")
    edu = draft["educations"][0]

    assert draft["full_name"] == ""
    assert draft["email_address"] == ""
    assert draft["phone_number"] == ""
    assert edu == {
        "institution_name": "",
        "degree_level": "",
        "major": "",
        "gpa": None,
        "graduation_year": None,
    }
    assert draft["experiences"] == []
    assert draft["skills"] == []
    assert draft["languages"] == []
    assert draft["preference"]["expected_salary"] is None
    assert draft["preference"]["current_domicile"] == ""
    assert draft["priority_choice"] is None
    assert draft["autofilled_fields"] == []


def test_parse_cv_does_not_match_campus_abbreviation_inside_words():
    """'itb' di dalam kata lain tidak boleh dianggap Institut Teknologi Bandung."""
    draft = parse_cv_text_to_draft_form("Bekerja di bidang digitbase dan sugmentasi data.")
    assert draft["educations"][0]["institution_name"] == ""


def test_parse_cv_skips_out_of_range_gpa():
    draft = parse_cv_text_to_draft_form("IPK: 4.5")
    assert draft["educations"][0]["gpa"] is None


def test_parse_cv_reads_salary_and_domicile_when_stated():
    text = (
        "Rizky Pratama, S.Kom.\n"
        "Ekspektasi gaji Rp 14.000.000 / bulan. Domisili Jakarta Selatan, siap relokasi."
    )
    draft = parse_cv_text_to_draft_form(text)
    assert draft["full_name"] == "Rizky Pratama"
    assert draft["preference"]["expected_salary"] == 14_000_000.0
    assert draft["preference"]["current_domicile"] == "Jakarta Selatan"

    draft_juta = parse_cv_text_to_draft_form("Expected salary: 12,5 juta")
    assert draft_juta["preference"]["expected_salary"] == 12_500_000.0


def test_guess_name_skips_labels_and_places():
    from src.ingestion.extractor import _guess_name

    assert _guess_name(["Hubungi", "Hubungi Bandung", "Jawa Barat", "Budi Santoso Putra"], "") == "Budi Santoso Putra"
    assert _guess_name(["Hubungi Bandung", "Contact Me", "Jawa Barat"], "") == ""
    assert _guess_name(["Siti Rahma", "Bandung"], "") == "Siti Rahma"


# Domisili dari baris kontak, alamat, dan lokasi di kepala CV; username akun tidak jadi keahlian

def _draft(text: str):
    from src.ingestion.extractor import parse_cv_text_to_draft_form

    return parse_cv_text_to_draft_form(text, application_id="", vacancy_id="VAC-X")


def test_domicile_read_from_contact_line_in_header():
    draft = _draft("Rani Sintetis\nrani@contoh.test | 081200009999 | Bandung\n\nKeahlian\nPython, SQL\n")
    assert draft["preference"]["current_domicile"] == "Bandung"


def test_domicile_read_from_address_line_takes_city_not_kelurahan():
    draft = _draft("Rani Sintetis\nJl. Mawar No. 1 RT/RW 02/03, Sukasari, Bogor, 16111\n\nKeahlian\nPython, SQL\n")
    assert draft["preference"]["current_domicile"] == "Bogor"


def test_domicile_read_from_location_line_under_contact_heading():
    text = "Rani Sintetis\n\nKeahlian\nPython, SQL\n\n## CONTACT\nCimahi, Jawa Barat\n"
    assert _draft(text)["preference"]["current_domicile"] == "Cimahi"


def test_domicile_left_empty_when_header_names_several_cities_or_only_office_and_birthplace():
    several = _draft("Rani Sintetis\nrani@contoh.test\nMakassar / Bandung / Jakarta\n")
    assert several["preference"]["current_domicile"] == ""
    office = (
        "Rani Sintetis\nI was born in Samarinda, East Kalimantan.\n\nPengalaman Kerja\n"
        "Backend Developer, PT Contoh Sintetis\nMay 2024 - Apr 2025 | Jakarta\n"
    )
    assert _draft(office)["preference"]["current_domicile"] == ""


def test_social_handle_city_and_stray_words_are_not_skills():
    text = (
        "Rani Sintetis\nlinkedin.com/in/ranisintetis\n\nKeahlian\n"
        "- Python\n- ranisintetis\n- linkedin.com\n- Bandung\n- in\n- Docker\n"
    )
    assert _draft(text)["skills"] == ["Python", "Docker"]


def test_year_range_in_job_line_is_not_a_phone_so_office_city_is_not_domicile():
    text = (
        "Rani Sintetis\nBackend Developer PT Contoh Sintetis 2022 - 2023 Jakarta, Indonesia\n"
        "QA Engineer PT Contoh Dua 2021 - 2022 Jakarta, Indonesia\n\nKeahlian\nPython, SQL\n"
    )
    assert _draft(text)["preference"]["current_domicile"] == ""
