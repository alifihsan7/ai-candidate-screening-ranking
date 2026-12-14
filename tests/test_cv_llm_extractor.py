"""Uji pengisian formulir dari CV dengan AI generatif (nilai harus ada di teks CV)."""

from __future__ import annotations

import asyncio
import json
from datetime import date
from typing import Any, Dict, List

import httpx
import pymupdf
import pytest

from auth_helpers import login_as_applicant
from src.ingestion.cv_parser import split_sections
from src.ingestion.extractor import parse_cv_text_to_draft_form
from src.ingestion.llm_extractor import extract_with_genai, grounded_sections
from src.screening.genai_client import GenAiSettings
from src.screening.pii_gate import build_cv_text_state

NAME = "Sekar Ayu Pramesti"
EMAIL = "sekar.pramesti@contoh.test"
PHONE = "081234567890"
TODAY = date(2026, 11, 18)

CV_TEXT = f"""{NAME}
Email: {EMAIL}
HP: {PHONE}
Tanggal lahir: 12 Mei 2001
Agama: Islam

Pengalaman Kerja
Data Analyst, PT Lintas Data Nusantara
Jan 2024 - Present
Membuat dashboard penjualan dengan Power BI; Menulis query SQL untuk laporan bulanan

Pendidikan
Universitas Padjadjaran
Sarjana Statistika, IPK 3,62, lulus 2023

Keahlian
SQL, Python, Power BI

Sertifikat
TOEFL ITP: 553

Proyek
Prediksi Churn Pelanggan - membangun model klasifikasi dengan Python dan scikit-learn
"""

GOOD_ANSWER: Dict[str, Any] = {
    "pendidikan": [
        {"kampus": "Universitas Padjadjaran", "jenjang": "D4/S1", "jurusan": "Statistika", "ipk": 3.62, "tahun_lulus": 2023}
    ],
    "pengalaman": [
        {
            "perusahaan": "PT Lintas Data Nusantara",
            "jabatan": "Data Analyst",
            "mulai": "Jan 2024",
            "selesai": "Present",
            "uraian": "Membuat dashboard penjualan dengan Power BI; Menulis query SQL untuk laporan bulanan",
        }
    ],
    "proyek": [{"nama": "Prediksi Churn Pelanggan", "peran": "membangun model klasifikasi", "teknologi": ["Python", "scikit-learn"]}],
    "keahlian": ["SQL", "Python", "Power BI"],
    "bahasa": [{"jenis_tes": "TOEFL_ITP", "skor": 553}],
}


class FakeLlm:
    def __init__(self, answer: Any = GOOD_ANSWER, status: int = 200) -> None:
        self.answer = answer
        self.status = status
        self.requests: List[httpx.Request] = []

    def handler(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if self.status != 200:
            return httpx.Response(self.status, json={"error": "x"})
        content = self.answer if isinstance(self.answer, str) else json.dumps(self.answer)
        return httpx.Response(200, json={"choices": [{"message": {"content": content}}]})


@pytest.fixture(autouse=True)
def _reset_breaker():
    from src.ingestion import llm_extractor

    llm_extractor.EXTRACT_BREAKER.reset()
    yield
    llm_extractor.EXTRACT_BREAKER.reset()


SETTINGS = GenAiSettings(base_url="http://router.test/v1", model="uji-gemini")


def _extract(llm: FakeLlm, text: str = CV_TEXT) -> Dict[str, Any]:
    draft = parse_cv_text_to_draft_form(text, application_id="", vacancy_id="VAC-BE-01")
    return asyncio.run(
        extract_with_genai(
            split_sections(text), draft, SETTINGS, transport=httpx.MockTransport(llm.handler), today=TODAY
        )
    )


def _state():
    sections = split_sections(CV_TEXT)
    from src.ingestion.llm_extractor import SECTION_MAP

    return build_cv_text_state({SECTION_MAP[k]: v for k, v in sections.items() if k in SECTION_MAP}, remove_terms=NAME.split())


def test_model_answer_fills_form_sections():
    draft = _extract(FakeLlm())
    assert draft["educations"] == [
        {"institution_name": "Universitas Padjadjaran", "degree_level": "D4/S1", "major": "Statistika", "gpa": 3.62, "graduation_year": 2023}
    ]
    exp = draft["experiences"][0]
    assert exp["company_name"] == "PT Lintas Data Nusantara" and exp["job_title"] == "Data Analyst"
    assert exp["duration_months"] == 35  # Jan 2024 - Nov 2026
    assert draft["portfolios"][0]["technologies_used"] == ["Python", "scikit-learn"]
    assert draft["languages"] == [{"test_type": "TOEFL_ITP", "score": 553.0}]
    assert {"SQL", "Python", "Power BI"} <= set(draft["skills"])
    assert draft["_extracted_by"] == "genai"
    assert draft["email_address"] == EMAIL  # data diri tetap dari pembaca kode
    assert "educations.0.gpa" in draft["autofilled_fields"]


def test_request_carries_no_personal_data():
    llm = FakeLlm()
    _extract(llm)
    raw = llm.requests[0].content.decode()
    for value in (NAME, "Sekar", EMAIL, PHONE, "12 Mei 2001", "Islam", "Agama"):
        assert value not in raw, value
    assert "PT Lintas Data Nusantara" in raw


def test_values_not_in_cv_are_dropped():
    fabricated = json.loads(json.dumps(GOOD_ANSWER))
    fabricated["pendidikan"][0].update({"ipk": 3.9, "tahun_lulus": 2022, "jenjang": "Sarjana"})
    fabricated["pengalaman"].append(
        {"perusahaan": "PT Karangan Fiktif", "jabatan": "Lead Engineer", "mulai": "2019", "selesai": "2020", "uraian": "x"}
    )
    fabricated["pengalaman"][0]["uraian"] = "Memimpin tim 20 orang membangun data lake di AWS"
    fabricated["keahlian"].append("Kubernetes")
    fabricated["bahasa"] = [{"jenis_tes": "IELTS", "skor": 7.5}]

    sections = grounded_sections(fabricated, _state(), TODAY)
    edu = sections["educations"][0]
    assert edu["gpa"] is None and edu["graduation_year"] is None and edu["degree_level"] == ""
    assert [e["company_name"] for e in sections["experiences"]] == ["PT Lintas Data Nusantara"]
    assert sections["experiences"][0]["job_scope_description"] == ""
    assert "Kubernetes" not in sections["skills"]
    assert "languages" not in sections


def test_redacted_values_are_never_used():
    answer = {"pengalaman": [{"perusahaan": "[dihapus]", "jabatan": "[dihapus]", "mulai": "", "selesai": "", "uraian": ""}]}
    assert grounded_sections(answer, _state(), TODAY) == {}


@pytest.mark.parametrize("llm", [FakeLlm(status=503), FakeLlm(answer="bukan json"), FakeLlm(answer={})])
def test_failure_keeps_code_draft(llm):
    code_draft = parse_cv_text_to_draft_form(CV_TEXT, application_id="", vacancy_id="VAC-BE-01")
    draft = _extract(llm)
    assert "_extracted_by" not in draft
    assert draft["experiences"] == code_draft["experiences"]


def test_cv_without_section_headings_sends_filtered_text():
    llm = FakeLlm()
    text = (
        f"{NAME}\n{EMAIL}\nMalang, 12 Mei 2001\nJl. Merdeka No. 5 RT 02 RW 03, Kec. Klojen\n"
        "Data Analyst di PT Lintas Data Nusantara, Jan 2024 - Present\n"
        "Universitas Padjadjaran, Statistika, IPK 3,62, lulus 2023\nAgama: Islam"
    )
    draft = _extract(llm, text=text)
    raw = llm.requests[0].content.decode()
    for value in ("Sekar", EMAIL, "12 Mei 2001", "Merdeka", "Klojen", "Islam"):
        assert value not in raw, value
    assert "PT Lintas Data Nusantara" in raw
    assert draft["_extracted_by"] == "genai"


def test_cv_with_only_personal_lines_sends_nothing():
    llm = FakeLlm()
    draft = _extract(llm, text=f"{NAME}\n{EMAIL}\n{PHONE}\nAgama: Islam")
    assert llm.requests == [] and "_extracted_by" not in draft


def test_typos_and_ocr_noise_are_tolerated_but_not_new_words():
    state = _state()
    answer = {
        "pengalaman": [{"perusahaan": "PT Lintas Data Nusantara", "jabatan": "Data Analist", "mulai": "Januari 2024", "selesai": "Present", "uraian": ""}],
        "keahlian": ["Power-BI", "Tableau"],
    }
    out = grounded_sections(answer, state, TODAY)
    assert out["experiences"][0]["job_title"] == "Data Analist"
    assert out["experiences"][0]["duration_months"] == 35  # bulan ditulis lain, tahunnya ada di CV
    assert out["skills"] == ["Power-BI"]


def test_year_only_duration_stays_unknown_and_detailed_dates_are_used():
    state = build_cv_text_state({"pengalaman": (
        "Backend Developer PT Contoh Teknologi 2020 - 2021\n"
        "Backend Developer PT Contoh Teknologi Sep 2020 - Jun 2021\nMembangun API"
    )})
    entry = {"perusahaan": "PT Contoh Teknologi", "jabatan": "Backend Developer",
             "mulai": "2020", "selesai": "2021", "uraian": "Membangun API"}
    assert grounded_sections({"pengalaman": [entry]}, state, TODAY)["experiences"][0]["duration_months"] is None
    entry.update(mulai="Sep 2020", selesai="Jun 2021")
    assert grounded_sections({"pengalaman": [entry]}, state, TODAY)["experiences"][0]["duration_months"] == 10
    # Tahunnya ada di CV, tetapi bulan karangan tidak boleh lolos grounding.
    entry.update(mulai="Jan 2020", selesai="Dec 2021")
    assert grounded_sections({"pengalaman": [entry]}, state, TODAY)["experiences"][0]["duration_months"] is None


def test_year_first_range_with_month_only_end_is_supported_but_invented_pairs_are_not():
    state = build_cv_text_state({"pengalaman": "2024 MEI - JUNI Dinas Pariwisata | Data Science\n2024 AGUST - NOV Telkom Bandung"})
    entry = {"perusahaan": "Dinas Pariwisata", "jabatan": "Data Science", "mulai": "2024 MEI", "selesai": "JUNI", "uraian": ""}
    assert grounded_sections({"pengalaman": [entry]}, state, TODAY)["experiences"][0]["duration_months"] == 2
    entry.update(mulai="2024 AGUST", selesai="NOV")
    assert grounded_sections({"pengalaman": [entry]}, state, TODAY)["experiences"][0]["duration_months"] == 4
    # Bulan akhir yang tidak bersebelahan dengan bulan mulai di CV tidak boleh lolos
    entry.update(mulai="2024 MEI", selesai="NOV")
    assert grounded_sections({"pengalaman": [entry]}, state, TODAY)["experiences"][0]["duration_months"] is None


def test_role_labels_are_removed_without_discarding_technical_or_soft_skills():
    state = build_cv_text_state({"keahlian": "Lecturer, Developer, Researcher, Quality Engineer, Python, Communication"})
    out = grounded_sections({"keahlian": ["Lecturer", "Developer", "Researcher", "Quality Engineer", "Python", "Communication"]}, state)
    assert out["skills"] == ["Python", "Communication"]
    assert grounded_sections({"keahlian": ["Lecturer"]}, state)["skills"] == []


def test_model_sections_are_not_mixed_with_code_parser_output():
    from src.ingestion.llm_extractor import merge_into_draft

    draft = {
        "experiences": [{"company_name": "PT A", "job_title": "Analis", "duration_months": 12, "job_scope_description": "Membuat laporan"}],
        "skills": ["Kode Saja"],
        "portfolios": [],
        "autofilled_fields": ["experiences", "skills"],
    }
    model = {
        "experiences": [{"company_name": "PT A", "job_title": "Analis", "duration_months": None, "job_scope_description": ""}],
        "skills": ["SQL"],
    }
    merged = merge_into_draft(draft, model)
    assert merged["experiences"][0]["duration_months"] is None
    assert merged["skills"] == ["SQL"]


def test_section_the_model_did_not_answer_stays_from_code_parser():
    from src.ingestion.llm_extractor import merge_into_draft

    draft = {"skills": ["Kode Saja"], "educations": [], "autofilled_fields": ["skills"]}
    merged = merge_into_draft(draft, {"experiences": [{"company_name": "PT A", "job_title": "Analis"}]})
    assert merged["skills"] == ["Kode Saja"]


def _single_column_pdf(text: str) -> bytes:
    doc = pymupdf.open()
    page = doc.new_page()
    y = 50
    for line in text.splitlines():
        page.insert_text((50, y), line, fontsize=10)
        y += 14
    return doc.tobytes()


def test_extract_endpoint_uses_genai_and_tells_applicant(monkeypatch):
    from functools import partial

    from starlette.testclient import TestClient

    from src.api import routes
    from src.api.main import app

    llm = FakeLlm()
    monkeypatch.setenv("LLM_BASE_URL", "http://router.test/v1")
    monkeypatch.setenv("LLM_MODEL", "uji-gemini")
    monkeypatch.setattr(
        routes, "extract_with_genai", partial(extract_with_genai, transport=httpx.MockTransport(llm.handler), today=TODAY)
    )
    with TestClient(app) as api:
        login_as_applicant(api)
        res = api.post(
            "/api/v1/extract-draft?vacancy_id=VAC-BE-01",
            files={"file": ("cv.pdf", _single_column_pdf(CV_TEXT), "application/pdf")},
        )
    assert res.status_code == 200, res.text
    draft = res.json()["draft_form"]
    assert draft["experiences"][0]["company_name"] == "PT Lintas Data Nusantara"
    assert any("bantuan AI" in note for note in draft["autofill_notes"])
    assert "_extracted_by" not in draft and "_education_sources" not in draft
    assert len(llm.requests) == 1


def test_switch_off_with_env(monkeypatch):
    from src.ingestion.llm_extractor import cv_llm_enabled

    monkeypatch.setenv("CV_EXTRACTOR_LLM", "0")
    assert cv_llm_enabled() is False
    monkeypatch.delenv("CV_EXTRACTOR_LLM")
    assert cv_llm_enabled() is True


def test_extractor_model_can_differ_from_narrator(monkeypatch):
    from src.ingestion.llm_extractor import extractor_settings

    monkeypatch.setenv("LLM_BASE_URL", "http://router.test/v1")
    monkeypatch.setenv("LLM_MODEL", "model-ringkasan")
    assert extractor_settings().model == "model-ringkasan"
    monkeypatch.setenv("CV_EXTRACTOR_MODEL", "model-cepat")
    assert extractor_settings().model == "model-cepat"
    monkeypatch.setenv("CV_EXTRACTOR_LLM", "0")
    assert extractor_settings() is None


def test_all_caps_values_are_tidied():
    answer = {"pengalaman": [{"perusahaan": "PT LINTAS DATA NUSANTARA", "jabatan": "DATA ANALYST", "mulai": "", "selesai": "", "uraian": ""}]}
    text = CV_TEXT.replace("Data Analyst, PT Lintas Data Nusantara", "DATA ANALYST, PT LINTAS DATA NUSANTARA")
    sections = split_sections(text)
    from src.ingestion.llm_extractor import SECTION_MAP

    state = build_cv_text_state({SECTION_MAP[k]: v for k, v in sections.items() if k in SECTION_MAP})
    exp = grounded_sections(answer, state, TODAY)["experiences"][0]
    assert exp["company_name"] == "PT Lintas Data Nusantara" and exp["job_title"] == "Data Analyst"


@pytest.mark.parametrize(
    "text,expected",
    [
        ("Web developer based in Cipinang Muara, Jakarta. Lulus 2020.", "Jakarta"),
        ("Alamat: Jl. Melati No. 3, Kec. Coblong, Kota Bandung, Jawa Barat 40132", "Bandung"),
        ("Domisili: Surabaya", "Surabaya"),
        ("Domisili saat ini di Bekasi.", "Bekasi"),
        ("Lulusan Universitas Gadjah Mada, bekerja di Jakarta", ""),
    ],
)
def test_domicile_only_when_written(text, expected):
    from src.ingestion.extractor import _guess_domicile

    assert _guess_domicile(text) == expected


def test_missing_fields_are_listed_for_applicant():
    from src.api.routes import _missing_fields

    draft = {
        "educations": [{"institution_name": "Universitas Padjadjaran", "major": "Statistika", "gpa": None, "graduation_year": 2023, "degree_level": "D4/S1"}],
        "experiences": [
            {"company_name": "PT A", "job_title": "Analis", "duration_months": 12, "job_scope_description": ""},
            {"company_name": "", "job_title": "Freelance", "duration_months": None, "job_scope_description": ""},
        ],
        "skills": ["SQL"],
        "preference": {"expected_salary": None, "current_domicile": "Bandung"},
    }
    missing = _missing_fields(draft)
    assert missing == [
        "IPK pendidikan terakhir",
        "nama perusahaan (1 dari 2 pengalaman)",
        "durasi kerja (1 dari 2 pengalaman)",
        "uraian pekerjaan (2 dari 2 pengalaman)",
        "gaji yang diharapkan",
    ]


@pytest.mark.parametrize(
    "line,expected",
    [
        ("• 2024 – TOEFL-ITP with 547 score by ETS", ("TOEFL_ITP", 547.0)),
        ("TOEFL ITP (2022): 550", ("TOEFL_ITP", 550.0)),
        ("TOEFL iBT 95", ("TOEFL_IBT", 95.0)),
        ("IELTS Academic overall 6.5", ("IELTS", 6.5)),
        ("TOEIC score of 785 (2022)", ("TOEIC", 785.0)),
        ("TOEFL Prediction 2023", None),
    ],
)
def test_language_scores_in_varied_wording(line, expected):
    languages = parse_cv_text_to_draft_form(line, application_id="", vacancy_id="VAC-BE-01")["languages"]
    if expected is None:
        assert languages == []
    else:
        assert (languages[0]["test_type"], languages[0]["score"]) == expected


def test_comma_heading_in_caps_starts_a_section():
    from src.ingestion.cv_parser import section_of_heading

    assert section_of_heading("SEMINAR, TRAINING & CERTIFICATION") == "certificate"
    assert section_of_heading("Go, Python, SQL") is None
    assert section_of_heading("Leadership, Teamwork") is None


def test_unrecognized_sections_still_reach_model_as_other_text():
    """Isi di luar bagian yang dikenali (misalnya skor TOEFL di bagian organisasi) tetap sampai ke model."""
    text = (
        "Pengalaman Kerja\nData Analyst, PT Lintas Data Nusantara\nJan 2024 - Present\n"
        "Pengalaman Organisasi\nKetua Panitia Dies Natalis 2019\n• 2024 – TOEFL-ITP with 547 score by ETS\n"
    )
    llm = FakeLlm(answer={**GOOD_ANSWER, "bahasa": [{"jenis_tes": "TOEFL_ITP", "skor": 547}]})
    draft = _extract(llm, text=text)
    sent = json.loads(json.loads(llm.requests[0].content)["messages"][1]["content"])
    assert "TOEFL-ITP with 547" in sent["teks_cv"]
    assert "Data Analyst" in sent["pengalaman"]
    assert draft["languages"] == [{"test_type": "TOEFL_ITP", "score": 547.0}]


def test_age_and_short_personal_lines_are_removed_before_sending():
    from src.screening.pii_gate import build_cv_text_state

    sections = {
        "teks_cv": "I'm a 27-yearold web developer based in Jakarta.\nMale\nIslam\nBerusia 25 tahun dan suka belajar.",
        "pendidikan": "Universitas Islam Indonesia, 2020",
        "pengalaman": "Membangun Single Page Application (3 years, 1 months)",
    }
    data = build_cv_text_state(sections).data
    sent = json.dumps(data, ensure_ascii=False)
    assert "27" not in data["teks_cv"] and "25" not in data["teks_cv"]
    assert "Male" not in sent and "\nIslam" not in data["teks_cv"]
    assert "web developer" in data["teks_cv"]
    assert "Universitas Islam Indonesia" in data["pendidikan"]
    assert "Single Page Application (3 years, 1 months)" in data["pengalaman"]


def test_html_escaped_ampersand_still_matches():
    """Docling menulis "&" sebagai "&amp;"; nama perusahaan dengan "&" tetap harus cocok."""
    text = "Pengalaman Kerja\nAPRIL 2015 – MAY 2015\nSURVEYOR, LMFE UNPAD &amp; OJK RI\nCollect data from peer surveyor\n"
    sections = split_sections(text)
    from src.ingestion.llm_extractor import SECTION_MAP

    state = build_cv_text_state({SECTION_MAP[k]: v for k, v in sections.items() if k in SECTION_MAP})
    answer = {"pengalaman": [{"perusahaan": "LMFE UNPAD & OJK RI", "jabatan": "SURVEYOR", "mulai": "APRIL 2015", "selesai": "MAY 2015", "uraian": ""}]}
    exp = grounded_sections(answer, state, TODAY)["experiences"][0]
    assert exp["company_name"] == "Lmfe Unpad & OJK RI"
    assert exp["duration_months"] == 2


def test_docling_text_is_unescaped():
    import html as _html

    assert _html.unescape("LMFE UNPAD &amp; OJK RI") == "LMFE UNPAD & OJK RI"


def test_provider_outage_skips_genai_for_a_while():
    from src.ingestion import llm_extractor

    llm_extractor.EXTRACT_BREAKER.reset()
    down = FakeLlm(status=503)
    _extract(down)
    assert len(down.requests) == 1 and llm_extractor.EXTRACT_BREAKER.is_open()

    later = FakeLlm()
    draft = _extract(later)
    assert later.requests == [] and "_extracted_by" not in draft  # langsung pembaca kode

    llm_extractor.EXTRACT_BREAKER.reset()
    assert _extract(later)["_extracted_by"] == "genai"


def test_bad_answer_does_not_trip_breaker():
    from src.ingestion import llm_extractor

    llm_extractor.EXTRACT_BREAKER.reset()
    _extract(FakeLlm(answer="bukan json"))
    assert not llm_extractor.EXTRACT_BREAKER.is_open()


class RaisingLlm(FakeLlm):
    """Penyedia yang melempar galat transport (batas waktu atau koneksi putus)."""

    def __init__(self, exc_type: type) -> None:
        super().__init__()
        self.exc_type = exc_type

    def handler(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        raise self.exc_type("uji", request=request)


def test_single_slow_cv_does_not_pause_genai_for_other_applicants():
    from src.ingestion import llm_extractor

    _extract(RaisingLlm(httpx.ReadTimeout))
    assert not llm_extractor.EXTRACT_BREAKER.is_open()
    # pelamar berikutnya tetap dibaca AI
    assert _extract(FakeLlm())["_extracted_by"] == "genai"


def test_consecutive_timeouts_pause_genai():
    from src.ingestion import llm_extractor

    _extract(RaisingLlm(httpx.ReadTimeout))
    _extract(RaisingLlm(httpx.ReadTimeout))
    assert llm_extractor.EXTRACT_BREAKER.is_open()


def test_success_between_timeouts_resets_the_count():
    from src.ingestion import llm_extractor

    _extract(RaisingLlm(httpx.ReadTimeout))
    _extract(FakeLlm())
    _extract(RaisingLlm(httpx.ReadTimeout))
    assert not llm_extractor.EXTRACT_BREAKER.is_open()


@pytest.mark.parametrize("exc_type", [httpx.ConnectError, httpx.ConnectTimeout])
def test_connection_failure_pauses_genai_at_once(exc_type):
    from src.ingestion import llm_extractor

    _extract(RaisingLlm(exc_type))
    assert llm_extractor.EXTRACT_BREAKER.is_open()


def test_long_skill_list_keeps_up_to_max_skills():
    from src.ingestion.cv_parser import MAX_SKILLS

    names = [f"Alat{i:02d}" for i in range(60)]
    text = CV_TEXT + "\n" + " ".join(names)
    draft = _extract(FakeLlm(dict(GOOD_ANSWER, keahlian=names)), text=text)
    assert len(draft["skills"]) == MAX_SKILLS > 30


def test_code_parser_reads_date_first_layout():
    """Cadangan saat AI generatif mati: tanggal di baris pertama, lalu "JABATAN, PERUSAHAAN"."""
    from src.ingestion.cv_parser import parse_experiences

    text = (
        "MARCH 2016 – JUNE 2016\nENUMERATOR, LPEM UNIV CONTOH & BPS JABAR\n"
        "This project measured household consumption.\n1. Collect data from 40 households.\n"
        "JULY 2017 – MAY 2019 (1 years, 11 months)\nDATA ANALYST, PT CONTOH MAJU\nBuilding dashboards.\n"
    )
    entries = parse_experiences(text, today=TODAY)
    assert [(e.job_title, e.company_name, e.duration_months) for e in entries] == [
        ("Enumerator", "Lpem Univ Contoh & BPS Jabar", 4),
        ("Data Analyst", "PT Contoh Maju", 23),
    ]
    assert "Collect data from 40 households" in entries[0].job_scope_description


def test_ocr_zero_inside_a_word_still_counts_as_written_in_the_cv():
    sections = {"pengalaman": "FULLSTACK DEVELOPER IN PT. SAMPLE (0S PT. UJI KERJA)\nJanuari 2024 - July 2024"}
    state = build_cv_text_state(sections)
    raw = {"pengalaman": [{"perusahaan": "PT. Sample (OS PT. Uji Kerja)", "jabatan": "Fullstack Developer",
                           "mulai": "Januari 2024", "selesai": "July 2024", "uraian": ""}]}
    out = grounded_sections(raw, state, today=date(2026, 11, 19))
    assert out["experiences"][0]["company_name"].lower().startswith("pt. sample")
    assert out["experiences"][0]["duration_months"] == 7


def test_token_usage_is_read_from_plain_and_streamed_responses():
    from src.screening.genai_client import usage_from_response

    plain = httpx.Response(200, json={"choices": [], "usage": {"prompt_tokens": 120, "completion_tokens": 30}})
    assert usage_from_response(plain) == (120, 30)
    sse = httpx.Response(
        200,
        text='data: {"choices": [{"delta": {"content": "{}"}}]}\n'
        'data: {"choices": [], "usage": {"prompt_tokens": 50, "completion_tokens": 7}}\ndata: [DONE]\n',
    )
    assert usage_from_response(sse) == (50, 7)
    assert usage_from_response(httpx.Response(200, json={"choices": []})) is None


# Sertifikasi bahasa selain TOEFL/IELTS/TOEIC

OTHER_CV_TEXT = CV_TEXT.replace(
    "TOEFL ITP: 553", "TOEFL ITP: 553\nJLPT N2, lulus 2022\nHSK 4 skor 265\nKursus Bahasa Jepang Dasar"
)


def _other_state():
    from src.ingestion.llm_extractor import SECTION_MAP

    sections = split_sections(OTHER_CV_TEXT)
    return build_cv_text_state({SECTION_MAP[k]: v for k, v in sections.items() if k in SECTION_MAP}, remove_terms=NAME.split())


def _languages_from(answer_languages):
    answer = json.loads(json.dumps(GOOD_ANSWER))
    answer["bahasa"] = answer_languages
    return grounded_sections(answer, _other_state(), TODAY).get("languages", [])


def test_other_language_with_level_and_score_is_kept_when_written_in_cv():
    langs = _languages_from(
        [
            {"jenis_tes": "OTHER", "nama_tes": "JLPT", "skor": None, "level": "N2"},
            {"jenis_tes": "OTHER", "nama_tes": "HSK 4", "skor": 265, "level": ""},
        ]
    )
    assert langs == [
        {"test_type": "OTHER", "test_name": "JLPT", "level": "N2"},
        {"test_type": "OTHER", "test_name": "HSK 4", "score": 265.0},
    ]


def test_other_language_not_in_cv_or_without_result_is_dropped():
    langs = _languages_from(
        [
            {"jenis_tes": "OTHER", "nama_tes": "DELF", "skor": None, "level": "B2"},
            {"jenis_tes": "OTHER", "nama_tes": "JLPT", "skor": None, "level": "N1"},
            {"jenis_tes": "OTHER", "nama_tes": "Kursus Bahasa Jepang Dasar", "skor": None, "level": ""},
            {"jenis_tes": "OTHER", "nama_tes": "", "skor": None, "level": "N2"},
        ]
    )
    assert langs == []


def test_skills_equal_to_social_handle_or_city_are_dropped_from_model_answer():
    from src.ingestion.llm_extractor import SECTION_MAP

    text = CV_TEXT.replace("SQL, Python, Power BI", "SQL, Python, Power BI, ranisintetis, Bandung")
    sections = split_sections(text)
    state = build_cv_text_state({SECTION_MAP[k]: v for k, v in sections.items() if k in SECTION_MAP}, remove_terms=NAME.split())
    answer = json.loads(json.dumps(GOOD_ANSWER))
    answer["keahlian"] = ["SQL", "Python", "Power BI", "ranisintetis", "Bandung"]
    assert grounded_sections(answer, state, TODAY)["skills"] == ["SQL", "Python", "Power BI", "ranisintetis"]
    assert grounded_sections(answer, state, TODAY, exclude_skills={"ranisintetis"})["skills"] == ["SQL", "Python", "Power BI"]


def test_model_that_labels_standard_test_as_other_is_redirected_to_standard_type():
    text = CV_TEXT.replace("TOEFL ITP: 553", "TOEFL 487\nIELTS 6.5\nTOEIC 800")
    from src.ingestion.llm_extractor import SECTION_MAP

    sections = split_sections(text)
    state = build_cv_text_state({SECTION_MAP[k]: v for k, v in sections.items() if k in SECTION_MAP}, remove_terms=NAME.split())
    answer = json.loads(json.dumps(GOOD_ANSWER))
    answer["bahasa"] = [
        {"jenis_tes": "OTHER", "nama_tes": "TOEFL", "skor": 487, "level": ""},
        {"jenis_tes": "OTHER", "nama_tes": "IELTS", "skor": 6.5, "level": ""},
        {"jenis_tes": "OTHER", "nama_tes": "TOEIC", "skor": 800, "level": ""},
    ]
    langs = grounded_sections(answer, state, TODAY)["languages"]
    assert [(x["test_type"], x["score"]) for x in langs] == [("TOEFL_ITP", 487.0), ("IELTS", 6.5), ("TOEIC", 800.0)]


# Umpan balik TIG, Desember 2026: perusahaan masuk jabatan, keahlian terpecah kurung atau berisi kalimat tugas

@pytest.mark.parametrize(
    "company, title, expected",
    [
        # Nama perusahaan ikut tertulis di jabatan
        ("PT Maju Jaya", "Software Engineer at PT Maju Jaya", ("PT Maju Jaya", "Software Engineer")),
        ("PT Maju Jaya", "Staff Admin di PT Maju Jaya", ("PT Maju Jaya", "Staff Admin")),
        ("Kopi Kenangan", "Kopi Kenangan | Barista Supervisor", ("Kopi Kenangan", "Barista Supervisor")),
        # Perusahaan kosong, jabatan berisi keduanya
        ("", "Data Analyst at PT Lintas Data", ("PT Lintas Data", "Data Analyst")),
        ("", "Quality Assurance Engineer PT Contoh Sentosa", ("PT Contoh Sentosa", "Quality Assurance Engineer")),
        ("", "PT Sumber Rejeki", ("PT Sumber Rejeki", "")),
        # Tertukar
        ("Backend Developer", "PT Karya Digital", ("PT Karya Digital", "Backend Developer")),
        ("Data Analyst", "", ("", "Data Analyst")),
        # Sudah benar atau ambigu: tidak diubah
        ("PT Maju Jaya", "Software Engineer", ("PT Maju Jaya", "Software Engineer")),
        ("", "Software Engineer, Backend", ("", "Software Engineer, Backend")),
        ("", "Software Engineer - Backend", ("", "Software Engineer - Backend")),
        ("", "Sales, Marketing Staff", ("", "Sales, Marketing Staff")),
    ],
)
def test_company_and_title_are_separated(company, title, expected):
    from src.ingestion.llm_extractor import fix_company_title

    assert fix_company_title(company, title) == expected


def test_model_answer_with_company_inside_title_is_split():
    state = build_cv_text_state({"pengalaman": "Software Engineer at PT Maju Jaya\nJan 2022 - Des 2023\nMembangun API"})
    answer = {"pengalaman": [{"perusahaan": "", "jabatan": "Software Engineer at PT Maju Jaya",
                              "mulai": "Jan 2022", "selesai": "Des 2023", "uraian": "Membangun API"}]}
    exp = grounded_sections(answer, state, TODAY)["experiences"][0]
    assert (exp["company_name"], exp["job_title"]) == ("PT Maju Jaya", "Software Engineer")


def test_skill_list_in_parentheses_is_split_and_notes_are_dropped():
    state = build_cv_text_state({"keahlian": "PHP (Laravel, CodeIgniter), Microsoft Office (Word, Excel), Jira (untuk manajemen tugas), Bahasa Inggris (Aktif)"})
    answer = {"keahlian": ["PHP (Laravel, CodeIgniter)", "Microsoft Office (Word, Excel)", "Jira (untuk manajemen tugas)",
                           "Bahasa Inggris (Aktif)"]}
    assert grounded_sections(answer, state)["skills"] == [
        "PHP", "Laravel", "CodeIgniter", "Microsoft Office", "Word", "Excel", "Jira", "Bahasa Inggris"
    ]


def test_task_sentences_are_not_skills_but_real_skills_stay():
    uraian = ("Membuat laporan penjualan bulanan untuk manajemen; Mengelola database pelanggan dengan MySQL; "
              "Developed REST API for mobile app")
    cv = {
        "pengalaman": f"Data Analyst, PT Lintas Data\nJan 2022 - Des 2023\n{uraian}",
        "keahlian": "Power BI, Microsoft Power BI, Design Thinking, Support Vector Machine, Problem Solving and Critical Thinking, "
                    "Metodologi Penelitian Kualitatif, Media Sosial Marketing",
    }
    state = build_cv_text_state(cv)
    answer = {
        "pengalaman": [{"perusahaan": "PT Lintas Data", "jabatan": "Data Analyst", "mulai": "Jan 2022", "selesai": "Des 2023",
                        "uraian": uraian}],
        "keahlian": [
            "Membuat laporan penjualan bulanan",            # kalimat tugas (kata kerja)
            "Mengelola database pelanggan dengan MySQL",    # kalimat tugas
            "Developed REST API for mobile app",             # kalimat tugas (bahasa Inggris)
            "laporan penjualan bulanan untuk manajemen",     # tersalin dari uraian
            "Power BI", "Microsoft Power BI", "Design Thinking", "Support Vector Machine",
            "Problem Solving and Critical Thinking", "Metodologi Penelitian Kualitatif", "Media Sosial Marketing",
        ],
    }
    assert grounded_sections(answer, state, TODAY)["skills"] == [
        "Power BI", "Microsoft Power BI", "Design Thinking", "Support Vector Machine",
        "Problem Solving and Critical Thinking", "Metodologi Penelitian Kualitatif", "Media Sosial Marketing",
    ]


def test_prompt_asks_for_separate_company_and_short_skills():
    from src.ingestion.llm_extractor import PROMPT_VERSION, SYSTEM_PROMPT

    assert PROMPT_VERSION == "ekstraksi-cv-v5"
    assert "Software Engineer at PT Maju Jaya" in SYSTEM_PROMPT
    assert "paling banyak 4 kata" in SYSTEM_PROMPT


def test_prompt_keeps_outsourcing_and_drops_talent_test_results():
    from src.ingestion.llm_extractor import SYSTEM_PROMPT

    assert "(OS PT Penyalur Jaya)" in SYSTEM_PROMPT
    assert "Peta Bakat" in SYSTEM_PROMPT


@pytest.mark.parametrize(
    "line",
    ["phone: +(62) 853 1111 2222", "+(62) 812-3456-7890", "(62) 812 3456 7890", "0853.1111.2222",
     "(021) 555 1234", "Telp 022-7654321", "+(65) 9123 4567"],
)
def test_phone_formats_never_reach_the_model(line):
    state = build_cv_text_state({"pengalaman": f"Web Developer\n{line}\nJan 2020 - Des 2023"})
    sent = " ".join(state.data.values())
    digits = "".join(ch for ch in line if ch.isdigit())
    assert digits[-7:] not in "".join(ch for ch in sent if ch.isdigit())
    assert "Jan 2020 - Des 2023" in sent


@pytest.mark.parametrize("text", ["Jan 2020 - Des 2023", "IPK 3,65 / 4,00", "TOEFL 550", "Laravel 10.48.2", "(2020 - 2022)"])
def test_dates_scores_and_versions_are_not_mistaken_for_phones(text):
    state = build_cv_text_state({"pengalaman": f"Web Developer\n{text}"})
    assert text in state.data["pengalaman"]


@pytest.mark.parametrize("value, expected", [("", 100.0), ("90", 90.0), ("abc", 100.0), ("0", 100.0)])
def test_extract_timeout_comes_from_env(monkeypatch, value, expected):
    from src.ingestion import llm_extractor

    monkeypatch.setenv("CV_EXTRACTOR_TIMEOUT", value)
    assert llm_extractor._extract_timeout() == expected


def test_extract_timeout_is_not_capped_by_llm_timeout(monkeypatch):
    import asyncio
    from src.ingestion import llm_extractor
    from src.screening.genai_client import GenAiSettings

    seen = {}

    class Spy:
        def __init__(self, settings, transport=None, breaker=None):
            seen["timeout"] = settings.timeout

        async def chat_json(self, *a, **k):
            raise llm_extractor.GenAiError("berhenti")

    monkeypatch.setattr(llm_extractor, "GenAiClient", Spy)
    monkeypatch.setattr(llm_extractor, "EXTRACT_TIMEOUT_SECONDS", 100.0)
    settings = GenAiSettings(base_url="http://contoh.invalid/v1", model="m", api_key="", timeout=60.0)
    sections = {"pengalaman": "Backend Developer\nPT Maju Jaya\nJan 2020 - Des 2022"}
    asyncio.run(llm_extractor.extract_with_genai(sections, {"experiences": []}, settings))
    assert seen["timeout"] == 100.0
