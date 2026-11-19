"""
Uji gerbang data pribadi dan mesin penilaian Jev sesuai Rule Screening CV - TIG,
dengan respons Jev tiruan.

Permintaan ke Jev dicegat di lapisan HTTP SDK, sehingga yang diperiksa adalah
isi permintaan yang benar-benar akan dikirim.
"""

from __future__ import annotations

import asyncio
import copy
import json
from typing import Any, Dict, List

import httpx2
import pytest
from typesafe_sdk import AsyncTypeSafeClient, RetryPolicy

from auth_helpers import login_as_applicant
from fake_jev import FakeJev
from src.domain.schemas import CampusTierConfig, EducationLevel, JobPositionRequirement, LanguageCertification
from src.ingestion.sanitizer import sanitize_and_isolate_pii
from src.screening.assessment_log import InMemoryAssessmentStore
from src.screening.jev_client import JevAssessor, JevClient, JevSettings
from src.screening.pii_gate import (
    ALLOWED_STATE_SCHEMA,
    JevState,
    PiiLeakError,
    assert_state_allowed,
    build_jev_state,
    scrub_free_text,
)
from src.screening.rubric import (
    MAX_SCORE_LEVELS,
    RUBRIC_VERSION,
    build_program_detail_questions,
    build_program_option_questions,
    build_single_questions,
    normalized,
)
from src.screening.rule_engine import assess_program, assess_single, resolve_program

CANDIDATE_NAME = "Yohanes Bramantyo Wicaksono"
CANDIDATE_EMAIL = "yohanes.bw@example.org"
CANDIDATE_PHONE = "081377712345"
BIRTH_DATE = "1996-02-29"
CAMPUS = "Universitas Kristen Satya Wacana"
GRADUATION_YEAR = 2017
NIK = "3374012902960003"
PROJECT_URL = "https://github.com/yohanesbw/ledger"

RAW_FORM: Dict[str, Any] = {
    "application_id": "APP-GATE-01",
    "vacancy_id": "VAC-BE-01",
    "full_name": CANDIDATE_NAME,
    "email_address": CANDIDATE_EMAIL,
    "phone_number": CANDIDATE_PHONE,
    "birth_date": BIRTH_DATE,
    "gender": "Laki-laki",
    "religion": "Kristen",
    "marital_status": "Menikah",
    "photo_url": "https://cdn.example.org/foto.jpg",
    "home_address": "Jl. Diponegoro 52, Salatiga",
    "social_media_links": ["https://linkedin.com/in/yohanesbw"],
    "is_fresh_graduate": False,
    "educations": [
        {
            "institution_name": CAMPUS,
            "degree_level": "D4/S1",
            "major": "Teknik Informatika",
            "gpa": 3.41,
            "graduation_year": GRADUATION_YEAR,
        }
    ],
    "experiences": [
        {
            "company_name": "PT Kas Digital Nusantara",
            "job_title": "Backend Engineer",
            "duration_months": 40,
            "start_year": 2018,
            "start_month": 3,
            "end_year": 2021,
            "end_month": 7,
            "job_scope_description": (
                "Membangun layanan pembayaran berbasis microservice dengan Golang dan PostgreSQL. "
                f"Referensi: {CANDIDATE_EMAIL}, {CANDIDATE_PHONE}, linkedin.com/in/yohanesbw, NIK {NIK}."
            ),
        }
    ],
    "portfolios": [
        {
            "project_name": "Ledger Service",
            "role_description": "Merancang ledger double-entry untuk rekonsiliasi harian.",
            "technologies_used": ["Golang", "PostgreSQL"],
            "project_url": PROJECT_URL,
        }
    ],
    "skills": ["Golang", "PostgreSQL", "Docker", "ASP.NET"],
    "languages": [{"test_type": "IELTS", "score": 7.0, "certificate_year": 2019}],
    "preference": {
        "expected_salary": 15_000_000,
        "current_domicile": "Salatiga",
        "willing_to_relocate": True,
    },
}

# Nilai yang tidak boleh muncul di permintaan ke Jev (Rule Bagian 5, plus data
# yang tidak dipakai menilai). Nama kampus hanya boleh bila tier kampus dinilai.
FORBIDDEN_VALUES = [
    CANDIDATE_NAME,
    CANDIDATE_EMAIL,
    CANDIDATE_PHONE,
    BIRTH_DATE,
    "Laki-laki",
    "Kristen",
    "Menikah",
    "foto.jpg",
    "Diponegoro",
    "linkedin.com",
    NIK,
    PROJECT_URL,
    "github.com",
]
FORBIDDEN_KEYS = {
    "full_name", "email_address", "phone_number", "birth_date", "gender", "religion",
    "marital_status", "photo_url", "home_address", "social_media_links",
    "institution_name", "graduation_year", "start_year", "start_month", "end_year",
    "end_month", "project_url", "certificate_year", "application_id", "vacancy_id",
}

# Tanpa daftar tier: nama kampus tidak berpengaruh, jadi tidak dikirim
REQUIREMENT = JobPositionRequirement(
    vacancy_id="VAC-BE-01",
    position_title="Backend Developer",
    recommended_majors=["Teknik Informatika", "Ilmu Komputer"],
    required_experience_months=24,
    key_competencies=["Golang", "PostgreSQL", "Docker"],
    key_qualifications=["Pengalaman membangun API produksi"],
    work_location="Jakarta",
    salary_bracket_min=10_000_000,
    salary_bracket_max=18_000_000,
)

TIERED = REQUIREMENT.model_copy(
    update={
        "campus_tiers": CampusTierConfig(
            tier_1_institutions=["Universitas Indonesia"],
            tier_2_institutions=[CAMPUS, "Universitas Diponegoro"],
        )
    }
)


def _clean_submission():
    _, submission = sanitize_and_isolate_pii(copy.deepcopy(RAW_FORM))
    return submission


def _run(fake: FakeJev, coro_factory, store: InMemoryAssessmentStore | None = None):
    async def run():
        client = fake.client()
        try:
            return await coro_factory(JevAssessor(client, store or InMemoryAssessmentStore()))
        finally:
            await client.aclose()

    return asyncio.run(run())


def _all_keys(value: Any) -> set:
    keys: set = set()
    if isinstance(value, dict):
        for k, v in value.items():
            keys.add(k)
            keys |= _all_keys(v)
    elif isinstance(value, list):
        for item in value:
            keys |= _all_keys(item)
    return keys


# Gerbang data pribadi

def test_jev_state_contains_only_allowlisted_sections():
    state = build_jev_state(_clean_submission())
    assert set(state.data) == set(ALLOWED_STATE_SCHEMA)
    assert state.data["pendidikan"] == [{"jenjang": "D4/S1", "jurusan": "Teknik Informatika", "ipk": 3.41}]
    assert state.data["pengalaman"][0]["durasi_bulan"] == 40
    assert "teknologi" in state.data["proyek"][0]
    assert state.data["bahasa"] == [{"jenis_tes": "IELTS", "skor": 7.0}]


def test_other_language_certification_sends_its_name_to_jev():
    submission = _clean_submission()
    other = {"test_type": "OTHER", "score": 85, "test_name": " JLPT N2 "}
    ielts = {"test_type": "IELTS", "score": 7.0, "test_name": "dibuang karena bukan OTHER"}
    langs = [LanguageCertification(**other), LanguageCertification(**ielts)]
    state = build_jev_state(submission.model_copy(update={"languages": langs}))
    assert state.data["bahasa"] == [
        {"jenis_tes": "OTHER", "skor": 85.0, "nama_tes": "JLPT N2"},
        {"jenis_tes": "IELTS", "skor": 7.0},
    ]


def test_other_language_certification_with_level_only_is_sent_without_score():
    submission = _clean_submission()
    langs = [LanguageCertification(test_type="OTHER", test_name="JLPT", level=" N2 ")]
    state = build_jev_state(submission.model_copy(update={"languages": langs}))
    assert state.data["bahasa"] == [{"jenis_tes": "OTHER", "nama_tes": "JLPT", "level_tes": "N2"}]


def test_language_certification_needs_score_or_level():
    with pytest.raises(ValueError):
        LanguageCertification(test_type="OTHER", test_name="JLPT")
    with pytest.raises(ValueError):
        LanguageCertification(test_type="IELTS", level="B2")
    assert LanguageCertification(test_type="IELTS", score=7, level="B2").level is None


def test_other_language_certification_without_name_sends_no_name_key():
    submission = _clean_submission()
    langs = [LanguageCertification(test_type="OTHER", score=85)]
    state = build_jev_state(submission.model_copy(update={"languages": langs}))
    assert state.data["bahasa"] == [{"jenis_tes": "OTHER", "skor": 85.0}]


def test_other_language_name_with_contact_is_scrubbed_before_sending():
    submission = _clean_submission()
    langs = [LanguageCertification(test_type="OTHER", score=1, test_name="HSK budi@contoh.test")]
    state = build_jev_state(submission.model_copy(update={"languages": langs}))
    assert "budi@contoh.test" not in json.dumps(state.data)


def test_high_school_education_without_gpa_is_allowed_and_not_sent_to_jev():
    submission = _clean_submission()
    edu = submission.educations[0].model_copy(update={"degree_level": EducationLevel.SMA_SMK, "gpa": None})
    state = build_jev_state(submission.model_copy(update={"educations": [edu]}))
    assert "ipk" not in state.data["pendidikan"][0]
    assert state.data["pendidikan"][0]["jenjang"] == "SMA/SMK"


def test_gpa_is_still_required_above_high_school():
    from pydantic import ValidationError

    from src.domain.schemas import EducationHistory

    base = {"institution_name": "Universitas Contoh", "major": "Informatika", "graduation_year": 2022}
    with pytest.raises(ValidationError):
        EducationHistory(degree_level="D4/S1", gpa=None, **base)
    assert EducationHistory(degree_level="SMA/SMK", gpa=None, **base).gpa is None


def test_fresh_graduate_checkbox_reaches_jev():
    """Rule Bagian 2: fresh graduate pada posisi junior dinilai dari potensi dan proyek."""
    assert build_jev_state(_clean_submission()).data["lulusan_baru"] is False
    fresh = _clean_submission().model_copy(update={"is_fresh_graduate": True})
    assert build_jev_state(fresh).data["lulusan_baru"] is True

    fake = FakeJev()
    _run(fake, lambda a: assess_single(a, fresh, REQUIREMENT))
    body = json.loads(fake.requests[0].content)
    assert body["state"]["lulusan_baru"] is True
    assert "lulusan_baru" in json.dumps(body["questions"]["skor_pengalaman"])


def test_outgoing_jev_request_never_contains_forbidden_fields():
    """Gagal bila kolom atau nilai terlarang ikut dalam permintaan HTTP ke Jev."""
    fake = FakeJev()
    _run(fake, lambda a: assess_single(a, _clean_submission(), REQUIREMENT))

    assert len(fake.requests) == 1
    raw_body = fake.requests[0].content.decode("utf-8")
    body = json.loads(raw_body)

    leaked_keys = _all_keys(body["state"]) & FORBIDDEN_KEYS
    assert not leaked_keys, f"Kolom terlarang terkirim ke Jev: {leaked_keys}"
    for value in [*FORBIDDEN_VALUES, CAMPUS, "Satya Wacana"]:
        assert value not in raw_body, f"Nilai terlarang terkirim ke Jev: {value!r}"
    assert str(GRADUATION_YEAR) not in json.dumps(body["state"])

    # Teks yang bukan data pribadi tetap terkirim utuh
    assert "layanan pembayaran berbasis microservice" in raw_body
    assert "ASP.NET" in raw_body


def test_candidate_text_only_travels_in_state_not_questions():
    fake = FakeJev()
    _run(fake, lambda a: assess_single(a, _clean_submission(), TIERED))
    questions_text = json.dumps(json.loads(fake.requests[0].content)["questions"], ensure_ascii=False)
    for candidate_text in ["layanan pembayaran", "Ledger Service", "PT Kas Digital", "Salatiga"]:
        assert candidate_text not in questions_text


def test_gate_rejects_unknown_keys_and_contact_patterns():
    state = build_jev_state(_clean_submission())

    with_extra = copy.deepcopy(state.data)
    with_extra["nama"] = CANDIDATE_NAME
    with pytest.raises(PiiLeakError, match="kunci tidak diizinkan"):
        assert_state_allowed(with_extra)

    nested_extra = copy.deepcopy(state.data)
    nested_extra["pendidikan"][0]["tahun_lulus"] = "2017"
    with pytest.raises(PiiLeakError, match="tahun_lulus"):
        assert_state_allowed(nested_extra)

    with_contact = copy.deepcopy(state.data)
    with_contact["pengalaman"][0]["uraian"] = f"hubungi {CANDIDATE_EMAIL}"
    with pytest.raises(PiiLeakError, match="email"):
        assert_state_allowed(with_contact)


def test_client_rejects_state_that_did_not_pass_the_gate():
    with pytest.raises(PiiLeakError):
        JevState(data={"keahlian": ["Golang"]}, _token=object())

    fake = FakeJev()
    with pytest.raises(TypeError):
        _run(fake, lambda a: a._client.ask({"keahlian": ["Golang"]}, {}))
    assert fake.requests == []


def test_client_rechecks_state_mutated_after_gate():
    state = build_jev_state(_clean_submission())
    state.data["nama"] = CANDIDATE_NAME
    fake = FakeJev()
    with pytest.raises(PiiLeakError):
        _run(fake, lambda a: a._client.ask(state, build_single_questions(REQUIREMENT)))
    assert fake.requests == []


@pytest.mark.parametrize(
    "text",
    [
        "email saya a.b@contoh.co.id",
        "WA 0812-3456-7890",
        "telp +62 812 3456 7890",
        "kontak +1 415 555 0100",
        "NIK 3174091203990001",
        "portofolio https://contoh.dev/saya",
        "github.com/saya",
        "IG @saya_dev",
    ],
)
def test_scrub_free_text_removes_contact_details(text):
    cleaned = scrub_free_text(text)
    assert "[dihapus]" in cleaned
    assert_state_allowed({"keahlian": [cleaned]})


def test_scrub_free_text_keeps_ordinary_work_text():
    text = "Memakai ASP.NET, Node.js, socket.io; 30 bulan; 1.000.000 transaksi/hari; Rp 14.000.000"
    assert scrub_free_text(text) == text


# Lowongan reguler (Rule Bagian 2-4)

def test_campus_name_sent_only_when_tier_list_applies():
    """Rule Bagian 4: kampus dinilai hanya pada lowongan reguler dengan daftar tier."""
    fake = FakeJev(tier_choice="tier_2")
    dossier = _run(fake, lambda a: assess_single(a, _clean_submission(), TIERED))
    body = json.loads(fake.requests[0].content)
    assert body["state"]["pendidikan"][0]["kampus"] == CAMPUS
    assert "tier_kampus" in body["questions"]
    assert dossier.resolved_campus_tier.value == "TIER_2"

    fake_no_tier = FakeJev()
    no_tier = _run(fake_no_tier, lambda a: assess_single(a, _clean_submission(), REQUIREMENT))
    assert CAMPUS not in fake_no_tier.requests[0].content.decode()
    assert no_tier.resolved_campus_tier.value == "NEUTRALIZED"

    program = TIERED.model_copy(update={"is_program_vacancy": True, "program_id": "PRG-X"})
    fake_program = FakeJev()
    _run(
        fake_program,
        lambda a: assess_program(a, _clean_submission(), [program], applied_vacancy_id=program.vacancy_id),
    )
    assert fake_program.requests
    assert all(CAMPUS not in r.content.decode() for r in fake_program.requests)


def test_final_score_comes_from_model_not_formula():
    """Rule Bagian 2: skor akhir ditentukan model AI; bobot hanya pedoman di instruksi."""
    fake = FakeJev(level_fraction=0.62)
    dossier = _run(fake, lambda a: assess_single(a, _clean_submission(), REQUIREMENT))

    # skor_akhir: nilai harapan / level tertinggi * 100 = 0.62 * 100 -> 62
    assert dossier.final_score == 62
    assert dossier.visual_band.value == "Sedang"
    assert dossier.sub_scores.score_skills == pytest.approx(62.0)
    assert dossier.scoring_engine == "jev"
    assert dossier.assessment_id

    questions = json.loads(fake.requests[0].content)["questions"]
    assert questions["skor_akhir"]["instructions"]["bobot_kriteria_persen"] == {
        "Keahlian & Kompetensi": 40,
        "Pengalaman Kerja": 35,
        "Pendidikan & IPK": 15,
        "Preferensi & Kondisi Kerja": 10,
    }
    assert {"skor_keahlian", "skor_pengalaman", "skor_pendidikan", "skor_preferensi"} <= set(questions)


def test_strengths_and_gaps_are_grounded_in_jev_answers():
    dossier = _run(FakeJev(), lambda a: assess_single(a, _clean_submission(), REQUIREMENT))
    assert "Memenuhi kompetensi kunci: Golang" in dossier.kelebihan
    assert "Belum terlihat bukti kompetensi kunci: PostgreSQL" in dossier.kekurangan
    assert dossier.executive_summary.startswith("Skor kecocokan")


def test_jev_failure_leaves_application_unscored():
    """Rule Bagian 6: "Belum dinilai" bila skor belum tersedia; tidak ada skor pengganti."""
    store = InMemoryAssessmentStore()
    dossier = _run(FakeJev(status_code=503), lambda a: assess_single(a, _clean_submission(), REQUIREMENT), store)
    assert dossier.final_score is None
    assert dossier.visual_band.value == "Belum Dinilai"
    assert store.history("APP-GATE-01") == []


def test_assessment_record_and_cache_for_identical_input():
    """Input sama memakai catatan tersimpan; penilaian ulang HR (force) menambah riwayat."""
    fake = FakeJev(model="jev-2026-09-30")
    store = InMemoryAssessmentStore()

    async def three(assessor):
        first = await assess_single(assessor, _clean_submission(), REQUIREMENT)
        second = await assess_single(assessor, _clean_submission(), REQUIREMENT)
        third = await assess_single(assessor, _clean_submission(), REQUIREMENT, force=True)
        return first, second, third

    first, second, third = _run(fake, three, store)
    assert len(fake.requests) == 2
    assert second.assessment_id == first.assessment_id != third.assessment_id

    records = store.history("APP-GATE-01")
    assert len(records) == 2
    record = records[0]
    assert record.requested_model == "jev-test-pinned"
    assert record.response_model == "jev-2026-09-30"
    assert record.rubric_version == RUBRIC_VERSION
    assert record.mode == "rule_single"
    assert len(record.input_fingerprint) == 64
    assert CANDIDATE_NAME not in record.model_dump_json()
    assert "layanan pembayaran" not in record.model_dump_json()


# Lowongan program (Rule Bagian 7)

def _option(vid: str, title: str) -> JobPositionRequirement:
    return REQUIREMENT.model_copy(
        update={"vacancy_id": vid, "position_title": title, "is_program_vacancy": True, "program_id": "PRG-T"}
    )


OPT_A = _option("OPT-A", "Trainee Teknologi")
OPT_B = _option("OPT-B", "Trainee Komersial")
OPT_C = _option("OPT-C", "Trainee Operasional")


def test_program_option_not_scored_by_ai_gets_85_percent_of_primary():
    fake = FakeJev(level_fraction=0.8, fail_when_contains="Trainee Komersial")
    dossier = _run(
        fake,
        lambda a: assess_program(a, _clean_submission(), [OPT_A, OPT_B, OPT_C], applied_vacancy_id="OPT-A"),
    )
    assert len(fake.requests) == 4  # 3 opsi + rincian subskor opsi utama
    by_id = {o.vacancy_id: o for o in dossier.program_options}
    assert by_id["OPT-A"].score == 80 and not by_id["OPT-A"].is_fallback_score
    assert by_id["OPT-B"].is_fallback_score and by_id["OPT-B"].score == 68  # round(0.85 * 80)
    assert dossier.final_score == 80
    assert "Paling sesuai" in by_id["OPT-A"].brief_rationale
    questions = json.loads(fake.requests[0].content)["questions"]
    assert "bobot_kriteria_persen" not in json.dumps(questions)


def test_program_primary_option_gets_four_subscores_without_weights():
    fake = FakeJev(level_fraction=0.5)
    dossier = _run(
        fake,
        lambda a: assess_program(
            a, _clean_submission(), [OPT_A, OPT_B], priority_ids=["OPT-B"], applied_vacancy_id="OPT-A"
        ),
    )
    assert dossier.vacancy_id == "OPT-B"
    assert dossier.sub_scores is not None and dossier.sub_scores.score_skills == pytest.approx(50.0)
    # Skor utama tetap dari skor_posisi opsi B, bukan dari subskor
    assert dossier.final_score == next(o.score for o in dossier.program_options if o.vacancy_id == "OPT-B")

    detail = [json.loads(r.content) for r in fake.requests if b"skor_keahlian" in r.content]
    assert len(detail) == 1
    assert set(detail[0]["questions"]) == {"skor_keahlian", "skor_pengalaman", "skor_pendidikan", "skor_preferensi"}
    assert "Trainee Komersial" in json.dumps(detail[0]["questions"])
    assert "bobot_kriteria_persen" not in json.dumps(detail[0]) and "daftar_tier_kampus" not in json.dumps(detail[0])


def test_program_keeps_main_score_when_subscore_detail_fails():
    fake = FakeJev(level_fraction=0.8, fail_when_contains="skor_keahlian")
    dossier = _run(
        fake,
        lambda a: assess_program(a, _clean_submission(), [OPT_A, OPT_B], applied_vacancy_id="OPT-A"),
    )
    assert dossier.final_score == 80
    assert dossier.sub_scores is None
    assert "Rincian subskor belum tersedia" in dossier.executive_summary


def test_program_unscored_when_primary_choice_fails():
    fake = FakeJev(fail_when_contains="Trainee Komersial")
    dossier = _run(
        fake,
        lambda a: assess_program(
            a, _clean_submission(), [OPT_A, OPT_B], priority_ids=["OPT-B"], applied_vacancy_id="OPT-A"
        ),
    )
    assert dossier.final_score is None
    assert dossier.visual_band.value == "Belum Dinilai"


def test_resolve_program_priorities():
    options = [OPT_A, OPT_B, OPT_C]
    scored = {"OPT-A": (70, "a"), "OPT-B": (85, "b"), "OPT-C": (85, "c")}

    primary, ranked = resolve_program(options, scored, [])
    assert primary == "OPT-B"  # seri 85 diputus urutan konfigurasi
    assert [(r.vacancy_id, r.priority_level, r.is_auto_priority) for r in ranked[:2]] == [
        ("OPT-B", 1, True),
        ("OPT-C", 2, True),
    ]
    assert ranked[2].priority_level is None

    primary, ranked = resolve_program(options, scored, ["OPT-A"])
    assert primary == "OPT-A"
    assert [(r.vacancy_id, r.priority_level, r.is_auto_priority) for r in ranked[:2]] == [
        ("OPT-A", 1, False),
        ("OPT-B", 2, True),
    ]


def test_score_questions_respect_typesafe_level_limit():
    """API TypeSafe menolak pertanyaan score dengan lebih dari 10 level (422)."""
    for questions in (
        build_single_questions(TIERED),
        build_program_option_questions(OPT_A),
        build_program_detail_questions(OPT_A),
    ):
        for name, question in questions.items():
            dumped = question.model_dump()
            if dumped["type"] == "score":
                assert len(dumped["criteria"]) <= MAX_SCORE_LEVELS, name


def test_normalized_score_scales_to_hundred():
    answer = {"type": "score", "score": 3.0, "legend": {"0": "a", "1": "b", "2": "c", "3": "d", "4": "e"}}
    assert normalized(answer) == pytest.approx(75.0)


def test_rubric_uses_consistent_scale_bonus_and_experience_context():
    from src.screening.rubric import DIMENSION_LEVELS, BONUS_NOTE

    questions = build_single_questions(REQUIREMENT)
    overall = questions["skor_akhir"].model_dump()
    experience = questions["skor_pengalaman"].model_dump()
    assert overall["criteria"] == DIMENSION_LEVELS
    assert BONUS_NOTE in overall["instructions"]["pertanyaan"]
    assert experience["instructions"]["kompetensi_kunci"] == REQUIREMENT.key_competencies
    assert "lulusan_baru" in overall["instructions"]["pertanyaan"]
    assert build_program_option_questions(OPT_A)["skor_posisi"].model_dump()["criteria"] == DIMENSION_LEVELS


def test_historical_ten_level_answer_still_normalizes_the_same():
    assert normalized({"score": 3.45, "legend": {str(i): str(i) for i in range(10)}}) == pytest.approx(38.3333333)


# API (penilaian selalu Jev)

def test_api_jev_engine_returns_pending_then_scores_in_background(monkeypatch):
    from starlette.testclient import TestClient

    from src.api import routes
    from src.api.main import app

    fake = FakeJev(level_fraction=0.9)
    monkeypatch.setattr(routes, "_assessor", JevAssessor(fake.client(), InMemoryAssessmentStore()))

    form = copy.deepcopy(RAW_FORM)
    with TestClient(app) as api:
        login_as_applicant(api)
        from auth_helpers import login_as_hr

        login_as_hr(api)
        res = api.post("/api/v1/candidates/submit", json=form)
        assert res.status_code == 200, res.text
        assert "final_score" not in res.json()  # pelamar tidak menerima skor
        app_id = res.json()["application_id"]

        # BackgroundTasks selesai sebelum TestClient mengembalikan respons
        scored = api.get(f"/api/v1/dossiers/{app_id}").json()
        assert scored["final_score"] == 90
        assert scored["scoring_engine"] == "jev"
        assert scored["assessment_status"] == "selesai"
        assert scored["applied_vacancy_id"] == "VAC-BE-01"

    raw = fake.requests[0].content.decode()
    state = json.loads(raw)["state"]
    assert not (_all_keys(state) & FORBIDDEN_KEYS)
    # VAC-BE-01 punya daftar tier, jadi nama kampus dikirim (Rule Bagian 4). Nama
    # kampus ini memuat kata "Kristen"; kolom agama sendiri tetap tidak terkirim.
    assert state["pendidikan"][0]["kampus"] == CAMPUS
    state_text = json.dumps(state, ensure_ascii=False)
    for value in FORBIDDEN_VALUES:
        if value in CAMPUS:
            continue
        assert value not in state_text


def test_failed_assessment_is_marked_and_retried(monkeypatch):
    """Gagal dibedakan dari sedang berjalan, lalu dicoba lagi sampai batas percobaan."""
    from starlette.testclient import TestClient

    from auth_helpers import login_as_hr
    from src.api import routes
    from src.api.main import app

    failing = FakeJev(status_code=503)
    monkeypatch.setattr(routes, "_assessor", JevAssessor(failing.client(), InMemoryAssessmentStore()))

    with TestClient(app) as api:
        login_as_applicant(api)
        login_as_hr(api)
        app_id = api.post("/api/v1/candidates/submit", json=copy.deepcopy(RAW_FORM)).json()["application_id"]
        dossier = api.get(f"/api/v1/dossiers/{app_id}").json()
        assert dossier["final_score"] is None
        assert dossier["assessment_status"] == "gagal"
        assert dossier["assessment_attempts"] == 1
        assert "Jev" in dossier["assessment_error"]

        # Percobaan ulang berkala berhasil setelah Jev pulih
        healthy = FakeJev(level_fraction=0.7)
        monkeypatch.setattr(routes, "_assessor", JevAssessor(healthy.client(), InMemoryAssessmentStore()))
        assert asyncio.run(routes.resume_assessments(include_failed=True)) >= 1
        dossier = api.get(f"/api/v1/dossiers/{app_id}").json()
        assert dossier["assessment_status"] == "selesai" and dossier["final_score"] == 70


def test_retries_stop_after_max_attempts(monkeypatch):
    from starlette.testclient import TestClient

    from auth_helpers import login_as_hr
    from src.api import routes
    from src.api.main import app

    monkeypatch.setattr(routes, "_assessor", JevAssessor(FakeJev(status_code=503).client(), InMemoryAssessmentStore()))
    with TestClient(app) as api:
        login_as_applicant(api)
        login_as_hr(api)
        app_id = api.post("/api/v1/candidates/submit", json=copy.deepcopy(RAW_FORM)).json()["application_id"]
        for _ in range(5):
            asyncio.run(routes.resume_assessments(include_failed=True))
        dossier = api.get(f"/api/v1/dossiers/{app_id}").json()
        assert dossier["assessment_attempts"] == routes.MAX_ASSESSMENT_ATTEMPTS

        # Permintaan nilai ulang oleh HR memulai hitungan dari awal
        res = api.post(f"/api/v1/dossiers/{app_id}/reassess")
        assert res.json()["assessment_attempts"] in (0, 1)


def test_interrupted_assessment_resumes(monkeypatch):
    """Lamaran yang masih "menunggu" saat layanan berhenti dinilai saat layanan mulai lagi."""
    from starlette.testclient import TestClient

    from auth_helpers import login_as_hr
    from src.api import routes
    from src.api.main import app
    from src.screening.rule_engine import pending_dossier
    from src.storage.repository import dossier_repo

    monkeypatch.setattr(routes, "_assessor", JevAssessor(FakeJev(level_fraction=0.8).client(), InMemoryAssessmentStore()))
    with TestClient(app) as api:
        login_as_applicant(api)
        login_as_hr(api)
        app_id = api.post("/api/v1/candidates/submit", json=copy.deepcopy(RAW_FORM)).json()["application_id"]
        # Simulasikan layanan berhenti sebelum penilaian selesai
        dossier_repo.save_dossier(pending_dossier(app_id, "VAC-BE-01").model_copy(update={"applied_vacancy_id": "VAC-BE-01"}))
        assert asyncio.run(routes.resume_assessments(include_failed=False)) >= 1
        assert api.get(f"/api/v1/dossiers/{app_id}").json()["final_score"] == 80


def test_project_without_role_is_accepted():
    from src.domain.schemas import CandidateProjectPortfolio

    project = CandidateProjectPortfolio(project_name="Fin pay Money", role_description="", technologies_used=[])
    assert project.role_description == ""


BONUS_REQUIREMENT = REQUIREMENT.model_copy(
    update={"key_qualifications": ["Pengalaman membangun API produksi", "Nilai tambah: Pengalaman Docker dan CI/CD"]}
)


def test_bonus_qualification_is_asked_as_bonus_and_never_a_shortfall():
    fake = FakeJev()
    dossier = _run(fake, lambda a: assess_single(a, _clean_submission(), BONUS_REQUIREMENT))

    questions = json.loads(fake.requests[0].content)["questions"]
    assert "bonus, bukan syarat wajib" in questions["kualifikasi_1"]["instructions"]
    assert "Pengalaman Docker dan CI/CD" in questions["kualifikasi_1"]["instructions"]
    assert "memenuhi kualifikasi" in questions["kualifikasi_0"]["instructions"]
    assert "bonus" in questions["skor_keahlian"]["instructions"]["pertanyaan"]

    # FakeJev menjawab kualifikasi_1 "belum terbukti": untuk nilai tambah itu bukan kekurangan
    assert not any("CI/CD" in item for item in dossier.kekurangan)
    assert not any("nilai tambah" in item.lower() for item in dossier.kelebihan)


def test_met_bonus_is_a_strength_and_not_counted_as_required():
    from src.domain.schemas import bonus_text

    assert bonus_text("Nilai Tambah: Docker") == "Docker"
    assert bonus_text("nilai tambah - Docker") == "Docker"
    assert bonus_text("Mampu membangun API") is None
    only_bonus = REQUIREMENT.model_copy(update={"key_qualifications": ["Nilai tambah: Docker"]})
    fake = FakeJev()
    dossier = _run(fake, lambda a: assess_single(a, _clean_submission(), only_bonus))
    assert "Memiliki nilai tambah: Docker" in dossier.kelebihan


def test_duty_items_are_display_only_and_keep_question_numbers_stable():
    from src.domain.schemas import is_duty, scored_qualifications

    assert is_duty("Tanggung jawab: Rancang API") and not is_duty("Mampu membangun API")
    requirement = REQUIREMENT.model_copy(
        update={"key_qualifications": ["Tanggung jawab: Rancang API", "Mampu membangun backend", "Nilai tambah: Docker"]}
    )
    assert scored_qualifications(requirement.key_qualifications) == ["Mampu membangun backend", "Nilai tambah: Docker"]

    fake = FakeJev()
    dossier = _run(fake, lambda a: assess_single(a, _clean_submission(), requirement))
    request = json.loads(fake.requests[0].content)
    questions = request["questions"]
    assert "kualifikasi_0" not in questions  # tanggung jawab tidak ditanyakan
    assert "memenuhi kualifikasi: Mampu membangun backend" in questions["kualifikasi_1"]["instructions"]
    assert "bonus" in questions["kualifikasi_2"]["instructions"]
    assert "Rancang API" not in json.dumps(request, ensure_ascii=False)
    assert not any("Rancang API" in item for item in [*dossier.kelebihan, *dossier.kekurangan])
