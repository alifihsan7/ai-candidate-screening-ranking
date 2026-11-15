"""
Uji gerbang data pribadi (PRD P-01 s.d. P-04, P-06) dan kerangka klien Jev
(S-05, S-06, S-08, S-09) dengan respons Jev tiruan.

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

from src.domain.schemas import JobPositionRequirement
from src.ingestion.sanitizer import sanitize_and_isolate_pii
from src.screening.assessment_log import InMemoryAssessmentStore
from src.screening.jev_client import JevAssessor, JevClient, JevSettings, JevUnavailableError
from src.screening.pii_gate import (
    ALLOWED_STATE_SCHEMA,
    JevState,
    PiiLeakError,
    assert_state_allowed,
    build_jev_state,
    scrub_free_text,
)
from src.screening.rubric import RUBRIC_VERSION, build_hybrid_questions, normalized_score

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

# Nilai yang tidak boleh muncul di mana pun dalam permintaan ke Jev (P-02, P-03, P-04)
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
    CAMPUS,
    "Satya Wacana",
    NIK,
    PROJECT_URL,
    "github.com",
]
# Nama kolom yang tidak boleh muncul sebagai kunci di permintaan
FORBIDDEN_KEYS = {
    "full_name", "email_address", "phone_number", "birth_date", "gender", "religion",
    "marital_status", "photo_url", "home_address", "social_media_links",
    "institution_name", "graduation_year", "start_year", "start_month", "end_year",
    "end_month", "project_url", "certificate_year", "application_id", "vacancy_id",
}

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


def _clean_submission():
    _, submission = sanitize_and_isolate_pii(copy.deepcopy(RAW_FORM))
    return submission


class FakeJev:
    """Transport tiruan: mencatat setiap permintaan dan menjawab semua pertanyaan."""

    def __init__(self, status_code: int = 200, model: str = "jev-2026-09-30") -> None:
        self.requests: List[httpx2.Request] = []
        self.status_code = status_code
        self.model = model

    def handler(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(request)
        if self.status_code != 200:
            return httpx2.Response(self.status_code, json={"detail": "unavailable"})
        body = json.loads(request.content)
        answers: Dict[str, Any] = {}
        for name, question in body["questions"].items():
            if question["type"] == "score":
                levels = len(question["criteria"])
                answers[name] = {
                    "type": "score",
                    "score": (levels - 1) * 0.75,
                    "confidence": 0.8,
                    "legend": {str(i): c for i, c in enumerate(question["criteria"])},
                    "probabilities": {str(i): 1 / levels for i in range(levels)},
                }
            elif question["type"] == "choice":
                labels = list(question["criteria"])
                answers[name] = {
                    "type": "choice",
                    "choice": labels[0],
                    "confidence": 0.9,
                    "probabilities": {label: 1 / len(labels) for label in labels},
                }
        return httpx2.Response(
            200,
            json={"model": self.model, "usage": {"input_tokens": 321, "output_tokens": 9}, "answers": answers},
        )

    def client(self) -> JevClient:
        sdk = AsyncTypeSafeClient(
            api_key="test-key-not-real",
            transport=httpx2.MockTransport(self.handler),
            compression=False,
            retry=RetryPolicy(max_retries=0),
        )
        return JevClient(sdk, JevSettings(model="jev-test-pinned", max_retries=0))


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


# ----------------------------------------------------------------------------
# Gerbang data pribadi
# ----------------------------------------------------------------------------

def test_jev_state_contains_only_allowlisted_sections():
    state = build_jev_state(_clean_submission())
    assert set(state.data) == set(ALLOWED_STATE_SCHEMA)
    assert state.data["pendidikan"] == [{"jenjang": "D4/S1", "jurusan": "Teknik Informatika", "ipk": 3.41}]
    assert state.data["pengalaman"][0]["durasi_bulan"] == 40
    assert "teknologi" in state.data["proyek"][0]
    assert state.data["bahasa"] == [{"jenis_tes": "IELTS", "skor": 7.0}]


def test_outgoing_jev_request_never_contains_forbidden_fields():
    """P-06: gagal bila kolom atau nilai terlarang ikut dalam permintaan HTTP ke Jev."""
    fake = FakeJev()

    async def run():
        client = fake.client()
        try:
            await JevAssessor(client, InMemoryAssessmentStore()).assess(_clean_submission(), REQUIREMENT)
        finally:
            await client.aclose()

    asyncio.run(run())

    assert len(fake.requests) == 1
    raw_body = fake.requests[0].content.decode("utf-8")
    body = json.loads(raw_body)

    leaked_keys = _all_keys(body["state"]) & FORBIDDEN_KEYS
    assert not leaked_keys, f"Kolom terlarang terkirim ke Jev: {leaked_keys}"
    for value in FORBIDDEN_VALUES:
        assert value not in raw_body, f"Nilai terlarang terkirim ke Jev: {value!r}"
    assert str(GRADUATION_YEAR) not in json.dumps(body["state"])

    # Teks yang bukan data pribadi tetap terkirim utuh
    assert "layanan pembayaran berbasis microservice" in raw_body
    assert "ASP.NET" in raw_body


def test_candidate_text_only_travels_in_state_not_questions():
    """S-09: instruksi dan rubrik berasal dari kode dan konfigurasi lowongan."""
    fake = FakeJev()

    async def run():
        client = fake.client()
        try:
            await JevAssessor(client, InMemoryAssessmentStore()).assess(_clean_submission(), REQUIREMENT)
        finally:
            await client.aclose()

    asyncio.run(run())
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
    nested_extra["pendidikan"][0]["kampus"] = CAMPUS
    with pytest.raises(PiiLeakError, match="kampus"):
        assert_state_allowed(nested_extra)

    with_contact = copy.deepcopy(state.data)
    with_contact["pengalaman"][0]["uraian"] = f"hubungi {CANDIDATE_EMAIL}"
    with pytest.raises(PiiLeakError, match="email"):
        assert_state_allowed(with_contact)


def test_client_rejects_state_that_did_not_pass_the_gate():
    with pytest.raises(PiiLeakError):
        JevState(data={"keahlian": ["Golang"]}, _token=object())

    fake = FakeJev()

    async def run():
        client = fake.client()
        try:
            await client.ask({"keahlian": ["Golang"]}, {})  # type: ignore[arg-type]
        finally:
            await client.aclose()

    with pytest.raises(TypeError):
        asyncio.run(run())
    assert fake.requests == []


def test_client_rechecks_state_mutated_after_gate():
    state = build_jev_state(_clean_submission())
    state.data["nama"] = CANDIDATE_NAME
    fake = FakeJev()

    async def run():
        client = fake.client()
        try:
            await client.ask(state, build_hybrid_questions(REQUIREMENT, experience_count=1))
        finally:
            await client.aclose()

    with pytest.raises(PiiLeakError):
        asyncio.run(run())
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


# ----------------------------------------------------------------------------
# Klien Jev dan catatan penilaian
# ----------------------------------------------------------------------------

def test_assessment_record_and_cache_for_identical_input():
    """S-05 dan S-06: satu catatan per penilaian; masukan sama tidak memanggil Jev lagi."""
    fake = FakeJev(model="jev-2026-09-30")
    store = InMemoryAssessmentStore()

    async def run():
        client = fake.client()
        try:
            assessor = JevAssessor(client, store)
            first = await assessor.assess(_clean_submission(), REQUIREMENT)
            second = await assessor.assess(_clean_submission(), REQUIREMENT)
            return first, second
        finally:
            await client.aclose()

    first, second = asyncio.run(run())

    assert len(fake.requests) == 1
    assert second.assessment_id == first.assessment_id
    assert first.requested_model == "jev-test-pinned"
    assert first.response_model == "jev-2026-09-30"
    assert first.rubric_version == RUBRIC_VERSION
    assert first.requirement_snapshot["vacancy_id"] == "VAC-BE-01"
    assert len(first.input_fingerprint) == 64
    assert first.input_tokens == 321
    assert {"kompetensi_0", "kompetensi_1", "kompetensi_2", "kualifikasi_0", "jurusan",
            "relevansi_pengalaman_0", "relevansi_bidang", "lingkup"} <= set(first.answers)
    assert first.answers["jurusan"]["choice"] == "sama"
    # Catatan tidak menyimpan data kandidat, hanya sidiknya
    assert CANDIDATE_NAME not in first.model_dump_json()
    assert "layanan pembayaran" not in first.model_dump_json()


def test_forced_reassessment_and_changed_requirement_call_jev_again():
    fake = FakeJev()
    store = InMemoryAssessmentStore()
    changed = REQUIREMENT.model_copy(update={"key_competencies": ["Golang", "Kubernetes"]})

    async def run():
        client = fake.client()
        try:
            assessor = JevAssessor(client, store)
            a = await assessor.assess(_clean_submission(), REQUIREMENT)
            b = await assessor.assess(_clean_submission(), REQUIREMENT, force=True)
            c = await assessor.assess(_clean_submission(), changed)
            return a, b, c
        finally:
            await client.aclose()

    a, b, c = asyncio.run(run())
    assert len(fake.requests) == 3
    assert a.input_fingerprint == b.input_fingerprint != c.input_fingerprint
    assert [r.assessment_id for r in store.history("APP-GATE-01")] == [a.assessment_id, b.assessment_id, c.assessment_id]


def test_jev_failure_raises_and_stores_nothing():
    """S-08: tidak ada skor pengganti; lamaran tetap "Belum dinilai"."""
    fake = FakeJev(status_code=503)
    store = InMemoryAssessmentStore()

    async def run():
        client = fake.client()
        try:
            await JevAssessor(client, store).assess(_clean_submission(), REQUIREMENT)
        finally:
            await client.aclose()

    with pytest.raises(JevUnavailableError):
        asyncio.run(run())
    assert store.history("APP-GATE-01") == []


def test_fresh_graduate_path_uses_potential_questions():
    questions = build_hybrid_questions(REQUIREMENT, experience_count=0, fresh_graduate_path=True)
    assert {"proyek_relevan", "potensi", "organisasi"} <= set(questions)
    assert not any(name.startswith("relevansi_pengalaman") for name in questions)


def test_normalized_score_scales_to_hundred():
    fake = FakeJev()

    async def run():
        client = fake.client()
        try:
            return await client.ask(
                build_jev_state(_clean_submission()),
                build_hybrid_questions(REQUIREMENT, experience_count=1),
            )
        finally:
            await client.aclose()

    response = asyncio.run(run())
    assert normalized_score(response.scores["kompetensi_0"]) == pytest.approx(75.0)
    assert normalized_score(response.scores["lingkup"]) == pytest.approx(75.0)
