"""
Uji pembacaan CV: parser bagian, OCR, Docling, dan pengecekan Jev.

Semua CV di sini sintetis (lihat tests/cv_fixtures.py).
"""

from __future__ import annotations

import asyncio
import json
import os
import shutil
from datetime import date

import httpx2
import pytest
from typesafe_sdk import AsyncTypeSafeClient, RetryPolicy

from cv_fixtures import EMAIL, NAME, PHONE, image_cv_pdf, text_cv_pdf
from auth_helpers import login_as_applicant
from src.ingestion.cv_parser import parse_education, parse_experiences, split_sections, split_title_company
from src.ingestion.document_reader import read_document
from src.ingestion.extractor import parse_cv_text_to_draft_form
from src.ingestion.jev_checks import check_draft_with_jev
from src.screening.jev_client import JevClient, JevSettings

TODAY = date(2026, 11, 15)

# Bentuk keluaran Docling: judul bagian "##", baris satu blok digabung jadi satu paragraf
DOCLING_MARKDOWN = f"""## {NAME.upper()}

Email : {EMAIL} Mobile : {PHONE}

## SKILLS

Programming Languages : Go, Python, SQL Frameworks : FastAPI, Gin, Laravel Database Systems : PostgreSQL, Redis Tools : Docker, Git, Jira

## CERTIFICATE

TOEFL ITP: 560

## EXPERIENCE

BACKEND ENGINEER (PT. SINAR DATA NUSANTARA) March 2022 - Present Membangun layanan pembayaran dengan Go dan PostgreSQL. JUNIOR DEVELOPER IN CV. KODE KREATIF Januari 2020 - Februari 2022 (2 years, 1 months) Mengembangkan aplikasi web Laravel untuk klien UMKM. KETUA HIMPUNAN MAHASISWA INFORMATIKA Agustus 2018 - Juli 2019 Memimpin 40 pengurus dan menyelenggarakan seminar.

## EDUCATION

POLITEKNIK NEGERI BANDUNG, GPA 3.58 Bachelor of Applied Science, Major in Informatics Engineering, 2019 SMK NEGERI 4 BANDUNG, Rekayasa Perangkat Lunak, 2015
"""

# Bentuk CV berlayout desain dengan setiap entri di barisnya sendiri
LINE_BASED_CV = """## EXPERIENCE
SENIOR FULLSTACK DEVELOPER (PT. CONTOH SOLUSI DIGITAL)
July 2024 - Present
FULLSTACK DEVELOPER IN PT. BANK CONTOH (OS PT. MITRA TENAGA)
Januari 2024 - July 2024
## FREELANCE WEBSITE AND ANDROID DEVELOPER
August 2017 - January 2021 (3 years, 6 months)
## INTERNSHIP IN TELKOM INDONESIA, CABANG CONTOH
Januari 2019 - Februari 2019 (2 month)
## EDUCATION HISTORY
STATE POLYTECHNIC OF CONTOH, GPA 3.65
Bachelor of Applied Science Degree, Major in Technical Information, 2020
## VOCATIONAL HIGH SCHOOL, MAJOR IN COMPUTER AND NETWORK ENGINEERING
SMKN 1 Contoh, 2016
"""


# Parser

def test_sections_ignore_entry_headings_that_are_not_section_names():
    sections = split_sections(LINE_BASED_CV)
    assert set(sections) == {"experience", "education"}
    assert "FREELANCE WEBSITE AND ANDROID DEVELOPER" in sections["experience"]
    assert "SMKN 1 Contoh" in sections["education"]


def test_experiences_from_merged_docling_paragraph():
    exps = parse_experiences(split_sections(DOCLING_MARKDOWN)["experience"], today=TODAY)
    assert [(e.job_title, e.company_name, e.duration_months) for e in exps] == [
        ("Backend Engineer", "PT. Sinar Data Nusantara", 57),
        ("Junior Developer", "CV. Kode Kreatif", 25),
        ("Ketua Himpunan Mahasiswa Informatika", "", 12),
    ]
    assert exps[0].job_scope_description == "Membangun layanan pembayaran dengan Go dan PostgreSQL."
    assert exps[1].job_scope_description == "Mengembangkan aplikasi web Laravel untuk klien UMKM."


def test_experiences_one_per_line_with_explicit_durations():
    exps = parse_experiences(split_sections(LINE_BASED_CV)["experience"], today=TODAY)
    assert [(e.job_title, e.company_name, e.duration_months) for e in exps] == [
        ("Senior Fullstack Developer", "PT. Contoh Solusi Digital", 29),
        ("Fullstack Developer", "PT. Bank Contoh (OS PT. Mitra Tenaga)", 7),
        ("Freelance Website and Android Developer", "", 42),
        ("Internship", "Telkom Indonesia, Cabang Contoh", 2),
    ]


def test_education_entries_merge_generic_school_line():
    edus = parse_education(split_sections(LINE_BASED_CV)["education"])
    assert [(e.institution_name, e.degree_level, e.major, e.gpa, e.graduation_year) for e in edus] == [
        ("State Polytechnic of Contoh", "D4/S1", "Technical Information", 3.65, 2020),
        ("SMKN 1 Contoh", "SMA/SMK", "Computer and Network Engineering", None, 2016),
    ]


def test_title_company_split_variants():
    assert split_title_company("PT Solusi Cloud (Backend Engineer, 30 bulan)") == ("Backend Engineer", "PT Solusi Cloud")
    assert split_title_company("PT Digital Nusantara - Backend Engineer") == ("Backend Engineer", "PT Digital Nusantara")
    assert split_title_company("Data Analyst at PT Contoh Analitika") == ("Data Analyst", "PT Contoh Analitika")


def test_draft_from_docling_markdown():
    draft = parse_cv_text_to_draft_form(DOCLING_MARKDOWN)
    assert draft["full_name"] == NAME
    assert draft["email_address"] == EMAIL
    assert draft["phone_number"] == PHONE
    assert [e["institution_name"] for e in draft["educations"]] == ["Politeknik Negeri Bandung", "SMK Negeri 4 Bandung"]
    assert draft["educations"][0]["gpa"] == 3.58
    assert len(draft["experiences"]) == 3
    assert {"Go", "Python", "FastAPI", "PostgreSQL", "Docker", "Jira"} <= set(draft["skills"])
    assert draft["languages"] == [{"test_type": "TOEFL_ITP", "score": 560.0}]


def test_skills_skip_sentences_and_bullet_symbols():
    draft = parse_cv_text_to_draft_form(
        "## OTHER SKILLS\n- « JIRA Management tools\n* Can analyze, design and implement database structures\n"
        "- « MS. Word, MS. Excel, MS. Power Point\n- » Detail oriented"
    )
    assert "JIRA Management tools" in draft["skills"]
    assert "MS. Excel" in draft["skills"]
    assert "Detail oriented" in draft["skills"]
    assert not any("analyze" in s or "«" in s for s in draft["skills"])


# Pembacaan berkas

needs_tesseract = pytest.mark.skipif(shutil.which("tesseract") is None, reason="tesseract tidak terpasang")


def test_text_pdf_read_without_ocr():
    result = read_document(text_cv_pdf(), "cv.pdf")
    assert result.method == "pymupdf" and not result.used_ocr
    assert "EXPERIENCE" in result.text


@needs_tesseract
def test_image_pdf_falls_back_to_tesseract_ocr():
    result = read_document(image_cv_pdf(), "cv.pdf")
    assert result.method == "pymupdf_ocr" and result.used_ocr
    assert "BACKEND ENGINEER" in result.text
    assert "POLITEKNIK NEGERI BANDUNG" in result.text


@needs_tesseract
def test_extract_endpoint_reads_image_cv_and_adds_ocr_note():
    from starlette.testclient import TestClient

    from src.api.main import app

    with TestClient(app) as api:
        login_as_applicant(api)
        res = api.post(
            "/api/v1/extract-draft?vacancy_id=VAC-BE-01",
            files={"file": ("cv-gambar.pdf", image_cv_pdf(), "application/pdf")},
        )
    assert res.status_code == 200, res.text
    draft = res.json()["draft_form"]
    assert draft["educations"][0]["institution_name"] == "Politeknik Negeri Bandung"
    assert "OCR" in draft["autofill_notes"][0]
    assert "_education_sources" not in draft


@pytest.mark.skipif(os.environ.get("RUN_DOCLING_TESTS") != "1", reason="memuat model Docling (~20 detik)")
@needs_tesseract
def test_docling_reads_two_column_image_cv(monkeypatch):
    monkeypatch.setenv("CV_READER", "docling")
    result = read_document(image_cv_pdf(), "cv.pdf")
    assert result.method == "docling_ocr"
    draft = parse_cv_text_to_draft_form(result.text)
    assert len(draft["experiences"]) == 3
    assert [e["institution_name"] for e in draft["educations"]] == ["Politeknik Negeri Bandung", "SMK Negeri 4 Bandung"]


# Pengecekan Jev

class FakeJev:
    def __init__(self) -> None:
        self.bodies: list = []

    def handler(self, request: httpx2.Request) -> httpx2.Response:
        body = json.loads(request.content)
        self.bodies.append(body)
        answers = {}
        for name, q in body["questions"].items():
            if q["type"] == "noul":
                # Entri ke-3 (organisasi) bukan pengalaman kerja
                answers[name] = {"type": "noul", "noul": 0.1 if name == "kerja_2" else 0.95}
            else:
                labels = list(q["criteria"])
                pick = "d4_s1" if name == "jenjang_0" else "sma_smk"
                answers[name] = {
                    "type": "choice",
                    "choice": pick,
                    "confidence": 0.9,
                    "probabilities": {lbl: (0.9 if lbl == pick else 0.1 / (len(labels) - 1)) for lbl in labels},
                }
        return httpx2.Response(200, json={"model": "jev-test", "usage": {"input_tokens": 10, "output_tokens": 1}, "answers": answers})

    def client(self) -> JevClient:
        sdk = AsyncTypeSafeClient(
            api_key="test-key-not-real",
            transport=httpx2.MockTransport(self.handler),
            compression=False,
            retry=RetryPolicy(max_retries=0),
        )
        return JevClient(sdk, JevSettings(model="jev-test", max_retries=0))


def test_jev_flags_non_work_entry_and_sets_degree_without_leaking_contacts():
    draft = parse_cv_text_to_draft_form(DOCLING_MARKDOWN)
    draft["educations"][1]["degree_level"] = ""  # misalnya kode tidak bisa menentukan
    fake = FakeJev()

    async def run():
        client = fake.client()
        try:
            await check_draft_with_jev(draft, client)
        finally:
            await client.aclose()

    asyncio.run(run())

    assert len(draft["autofill_notes"]) == 1
    assert "Ketua Himpunan Mahasiswa Informatika" in draft["autofill_notes"][0]
    assert draft["educations"][1]["degree_level"] == "SMA/SMK"
    assert len(draft["experiences"]) == 3  # tidak dihapus otomatis; kandidat yang memutuskan

    sent = json.dumps(fake.bodies[0], ensure_ascii=False)
    for value in (EMAIL, PHONE, "Raka", "Wiguna"):
        assert value not in sent
    questions = json.dumps(fake.bodies[0]["questions"], ensure_ascii=False)
    assert "Sinar Data" not in questions and "Politeknik" not in questions


# CV dua kolom yang teksnya terbaca berurutan dan terpecah antar baris (sintetis)

WRAPPED_CV = """DESAINER WEB
BUDI
SANTOSO WIJAYA
GET IN CONTACT
Email : budisantosowijaya@contoh.test
ABOUT ME
I'm Budi Santoso Wijaya, a web developer based in Cipinang
Murara, Jakarta.
AREAS OF EXPERTISE
Programming Languages :
HTML, CSS, PHP,
Python, GO
Frameworks :
Laravel, VueJs,
Nuxt3
Can analyze, design and
implement database structures
Address 1 : Jl. Contoh No. 1, Kec. Satu, Kab. Dua, Jawa Timur 61000
EXPERIENCE
SENIOR DEVELOPER (PT. CONTOH MAJU
BERSAMA INDONESIA)
July 2024 - Present
FULLSTACK DEVELOPER IN PT. SAMPLE (OS PT. UJI
KERJA)
Januari 2024 — July 2024
FREELANCE IT SUPPORT
Februaty 2015 - February 2021 (6 years)
EDUCATION HISTORY
POLITEKNIK CONTOH, GPA 3.50
Bachelor of Applied Science Degree, Major in Information Technology, 2020
VOCATIONAL HIGH SCHOOL, MAJOR IN COMPUTER AND
NETWORK ENGINEERING
SMKN 1 Contoh, 2016
"""


def test_wrapped_layout_cv_is_read_completely():
    draft = parse_cv_text_to_draft_form(WRAPPED_CV)
    assert draft["full_name"] == "Budi Santoso Wijaya"
    assert draft["preference"]["current_domicile"] == "Jakarta"

    experiences = draft["experiences"]
    assert [e["job_title"] for e in experiences] == ["Senior Developer", "Fullstack Developer", "Freelance IT Support"]
    assert experiences[0]["company_name"] == "PT. Contoh Maju Bersama Indonesia"
    # "July 2024 - Present" bergantung tanggal hari ini; hitung pakai fungsi yang sama
    from src.ingestion.cv_parser import months_between

    assert [e["duration_months"] for e in experiences] == [months_between("July 2024", "Present"), 7, 72]

    college, school = draft["educations"]
    assert college["gpa"] == 3.5
    assert school["degree_level"] == "SMA/SMK"
    assert school["gpa"] is None
    assert school["major"].lower() == "computer and network engineering"


def test_skills_exclude_address_lines_and_cut_off_sentences():
    skills = parse_cv_text_to_draft_form(WRAPPED_CV)["skills"]
    assert {"HTML", "PHP", "Laravel", "VueJs", "Nuxt3"} <= set(skills)
    assert not any("Jl." in s or "Kab." in s or "Jawa Timur" in s for s in skills)
    assert "design and" not in skills
    assert "Can analyze" not in skills


def test_month_typo_still_gives_a_duration():
    from src.ingestion.cv_parser import months_between

    assert months_between("Februaty 2015", "February 2021") == months_between("February 2015", "February 2021")
    assert months_between("Februaty 2015", "February 2021") is not None


# Pola dari uji 19 CV nyata (isi di sini sintetis)

def test_name_on_same_line_as_email_and_phone():
    cv = "## RELATED EXPERIENCE\nRaka Wibisana raka.wibisana@contoh.test 081200000000 Cimahi\nFull Stack Developer PT Contoh (01/2020 - 02/2022)"
    assert parse_cv_text_to_draft_form(cv)["full_name"] == "Raka Wibisana"


def test_name_as_heading_further_down_with_email_spelled_differently():
    cv = (
        "## TENTANG SAYA\nPengajar dan programmer.\n## SELENGKAPNYA TENTANG SAYA\nhttps://contoh.test/x\n"
        "## RIZAL MAHENDRA YUSUF\nPELAJAR/MAHASISWA\nrizaalmyusuf@contoh.test\n## PENGALAMAN KERJA\nGuru"
    )
    assert parse_cv_text_to_draft_form(cv)["full_name"] == "Rizal Mahendra Yusuf"


def test_name_glued_to_letter_spaced_heading():
    cv = "## CONTACT\nbayu@sanjaya.co.id\n## ABOUT ME S O F TWA R E E NG I N E E R Bayu Sanjaya\nSaya engineer."
    assert parse_cv_text_to_draft_form(cv)["full_name"] == "Bayu Sanjaya"


def test_headline_with_tech_words_is_not_a_name():
    cv = "Full-Stack Development Laravel Php\n## Dimas Arya\n## Ringkasan\nProgrammer.\nemail: lain@contoh.test"
    assert parse_cv_text_to_draft_form(cv)["full_name"] == "Dimas Arya"


def test_markdown_links_around_every_line_are_removed():
    cv = (
        "[Raka Wibisana](https://scan.contoh.test/a)\n[raka.wibisana@contoh.test](https://scan.contoh.test/a)\n"
        "## [PENDIDIKAN](https://scan.contoh.test/a)\n[2016 - 2020 Universitas Contoh | Teknik Informatika](https://scan.contoh.test/a)"
    )
    sections = split_sections(cv)
    assert "education" in sections
    assert "https" not in sections["education"]


@pytest.mark.parametrize(
    "heading, section",
    [
        ("## Education Level", "education"),
        ("## Skills, Achievements & Other Experience", "skills"),
        ("## PENGALAMAN ORGNAISASI", "organization"),
        ("## FRAMEWORK KNOWLEDGE", "skills"),
        ("## INFORMASI TAMBAHAN", "skills"),
        ("## PRESTASI YANG BERKAITAN", "award"),
        ("## DESKRIPSI", "about"),
    ],
)
def test_more_section_headings_are_recognized(heading, section):
    from src.ingestion.cv_parser import section_of_heading

    assert section_of_heading(heading) == section


def test_degree_line_written_above_the_campus_belongs_to_that_campus():
    section = (
        "Bachelor's Degree in Information System\nUniversitas Contoh Raya | Jakarta Barat Sep 2015\n"
        "Associate's Degree in Computer Engineering\nBandung State Polytechnic | Bandung Sep 2012"
    )
    entries = parse_education(section)
    assert [e.degree_level for e in entries] == ["D4/S1", "D3"]


def test_campus_name_in_capitals_with_degree_line_above():
    entries = parse_education("Bachelor Degree of Information System\nHASANUDDIN UNIVERSITY\nAug 2015 - Feb 2020\nGPA: 3.50")
    assert entries[0].degree_level == "D4/S1"
    assert entries[0].gpa == 3.5


def test_experience_formats_from_real_cvs():
    section = (
        "Backend Developer\nPT. Contoh Teknologi - Bandung, Indonesia | | April, 2023 - April, 2024\n- Membangun API.\n"
        "Full stack Developer\nPT.Inovasi Contoh l Bandung\nNovember 2019 - Februari 2021\nMengembangkan layanan.\n"
        "Senior Web Developer (Sep 2021 - Current)\nContoh Niaga CV - Bandung, Jawa Barat\n- Built web apps.\n"
        "Quality Assurance Engineer PT Wahana Contoh 2018 - 2019 Jakarta, Indonesia\n"
    )
    got = [(e.job_title, e.company_name) for e in parse_experiences(section, today=date(2026, 11, 19))]
    assert ("Full stack Developer", "PT.Inovasi Contoh") in got
    assert ("Senior Web Developer", "Contoh Niaga CV") in got
    assert ("Quality Assurance Engineer", "PT Wahana Contoh") in got
    assert any(title == "Backend Developer" or company.startswith("PT. Contoh Teknologi") for title, company in got)


@pytest.mark.parametrize(
    "start, end, months",
    [
        ("April, 2023", "April, 2024", 13),
        ("September,2021", "September,2022", 13),
        ("2024 MEI", "JUNI", 2),
        ("2024 AGUST", "NOV", 4),
        ("2023 NOV", "FEB", 4),
    ],
)
def test_date_forms_copied_by_the_model_give_a_duration(start, end, months):
    from src.ingestion.cv_parser import months_between

    assert months_between(start, end, today=date(2026, 11, 19)) == months


@pytest.mark.parametrize("start,end", [("2020", "2021"), ("2020", "Jun 2021"), ("Sep 2020", "2021"), ("2016", "Present")])
def test_year_only_period_does_not_invent_months(start, end):
    from src.ingestion.cv_parser import months_between

    assert months_between(start, end, date(2026, 11, 19)) is None


def test_role_labels_are_not_skills_in_code_parser():
    from src.ingestion.cv_parser import parse_skill_items

    assert parse_skill_items("Lecturer, Developer, Researcher, Quality Engineer, SQL, Leadership") == ["SQL", "Leadership"]


def test_city_and_separator_before_title_are_dropped():
    """Umpan balik TIG: "PT X - Bandung | Data Engineer" tidak boleh menyisakan "| " di jabatan."""
    text = (
        "PENGALAMAN KERJA\n"
        "PT Sumber Data Mandiri - Bandung | Data Engineer Intern\n"
        "Jul 2021 - Feb 2022\n"
        "- Membuat pipeline ETL harian dengan Python\n"
    )
    exp = parse_cv_text_to_draft_form(text)["experiences"][0]
    assert (exp["company_name"], exp["job_title"]) == ("PT Sumber Data Mandiri", "Data Engineer Intern")
