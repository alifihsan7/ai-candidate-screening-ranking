"""Uji penulis ringkasan AI generatif (Jev tetap memberi angka)."""

from __future__ import annotations

import asyncio
import copy
import json
from typing import Any, Dict, List

import httpx
import pytest

from test_jev_screening import (
    CAMPUS,
    CANDIDATE_EMAIL,
    CANDIDATE_NAME,
    RAW_FORM,
    REQUIREMENT,
    FakeJev,
    _clean_submission,
    _run,
)
from src.screening.assessment_log import InMemoryAssessmentStore
from src.screening.jev_client import JevAssessor
from src.screening.narrator import Narrator, NarratorSettings, build_facts, narrate
from src.screening.pii_gate import build_jev_state
from src.screening.rule_engine import assess_single

GOOD = {
    "ringkasan": "Kandidat cukup cocok untuk posisi ini dengan pengalaman backend 40 bulan dan IPK 3,41.",
    "kelebihan": ["Pengalaman membangun layanan pembayaran dengan Golang dan PostgreSQL."],
    "kekurangan": ["Belum terlihat bukti untuk salah satu kompetensi kunci."],
}


class FakeLlm:
    def __init__(self, content: Any = GOOD, *, status: int = 200, stream: bool = False) -> None:
        self.content = content
        self.status = status
        self.stream = stream
        self.requests: List[httpx.Request] = []

    def handler(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if self.status != 200:
            return httpx.Response(self.status, json={"error": "x"})
        text = self.content if isinstance(self.content, str) else json.dumps(self.content, ensure_ascii=False)
        if self.stream:
            half = len(text) // 2
            chunks = [text[:half], text[half:]]
            body = "".join(
                "data: " + json.dumps({"choices": [{"delta": {"content": c}}]}) + "\n\n" for c in chunks
            ) + "data: [DONE]\n\n"
            return httpx.Response(200, text=body, headers={"content-type": "text/event-stream"})
        return httpx.Response(200, json={"choices": [{"message": {"content": text}}]})

    def narrator(self, api_key: str = "") -> Narrator:
        settings = NarratorSettings(base_url="http://router.test/v1", model="uji-gemini", api_key=api_key)
        return Narrator(settings, transport=httpx.MockTransport(self.handler))


def _scored_dossier():
    return _run(FakeJev(level_fraction=0.75), lambda a: assess_single(a, _clean_submission(), REQUIREMENT))


def _narrate(llm: FakeLlm, dossier=None, api_key: str = ""):
    dossier = dossier or _scored_dossier()
    state = build_jev_state(_clean_submission(), include_campus=False)
    return dossier, asyncio.run(narrate(llm.narrator(api_key), dossier, REQUIREMENT, state))


def test_narrative_replaces_code_text_but_not_scores():
    llm = FakeLlm()
    before, after = _narrate(llm, api_key="kunci-uji")
    assert after.executive_summary == GOOD["ringkasan"]
    assert after.kelebihan == GOOD["kelebihan"] and after.kekurangan == GOOD["kekurangan"]
    assert after.narrative_source == "uji-gemini"
    assert after.final_score == before.final_score and after.sub_scores == before.sub_scores

    request = llm.requests[0]
    assert str(request.url) == "http://router.test/v1/chat/completions"
    assert request.headers["authorization"] == "Bearer kunci-uji"
    body = json.loads(request.content)
    facts = json.loads(body["messages"][1]["content"])
    assert facts["skor_akhir"] == before.final_score
    assert facts["temuan_kelebihan"] == before.kelebihan


def test_request_carries_no_personal_data():
    llm = FakeLlm()
    _narrate(llm)
    raw = llm.requests[0].content.decode()
    for value in (CANDIDATE_NAME, CANDIDATE_EMAIL, CAMPUS, "Kristen", "Laki-laki", "Menikah", "Jl. Diponegoro"):
        assert value not in raw, value


def test_streamed_response_is_supported():
    _, after = _narrate(FakeLlm(stream=True))
    assert after.executive_summary == GOOD["ringkasan"]


def test_fenced_json_is_supported():
    _, after = _narrate(FakeLlm("```json\n" + json.dumps(GOOD) + "\n```"))
    assert after.narrative_source == "uji-gemini"


@pytest.mark.parametrize(
    "content",
    [
        {**GOOD, "ringkasan": "Kandidat pria berpengalaman 40 bulan sebagai backend engineer di bidang pembayaran."},
        {**GOOD, "ringkasan": "Kandidat lulus tahun 2019 dan berpengalaman sebagai backend engineer pembayaran."},
        {**GOOD, "kelebihan": ["Skor kandidat 97, sangat tinggi untuk posisi ini."]},
        {**GOOD, "kelebihan": ["Bisa dihubungi di kandidat@contoh.test untuk wawancara."]},
        {"ringkasan": "pendek"},
        "bukan json sama sekali",
    ],
    ids=["gender", "tahun", "angka-karangan", "kontak", "terlalu-pendek", "bukan-json"],
)
def test_bad_output_falls_back_to_code_text(content):
    before, after = _narrate(FakeLlm(content))
    assert after == before
    assert after.narrative_source is None


def test_provider_error_falls_back_to_code_text():
    before, after = _narrate(FakeLlm(status=503))
    assert after == before


def test_salary_in_millions_and_months_in_years_are_accepted():
    content = {
        **GOOD,
        "ringkasan": "Kandidat berpengalaman sekitar 3 tahun dan mengharapkan gaji Rp15 juta, sesuai kisaran posisi.",
    }
    _, after = _narrate(FakeLlm(content))
    assert after.narrative_source == "uji-gemini"


def test_unscored_dossier_is_not_sent():
    from src.screening.rule_engine import pending_dossier

    llm = FakeLlm()
    pending = pending_dossier("APP-X", REQUIREMENT.vacancy_id)
    _, after = _narrate(llm, dossier=pending)
    assert after == pending and llm.requests == []


def test_settings_disabled_without_env(monkeypatch):
    monkeypatch.delenv("LLM_BASE_URL", raising=False)
    monkeypatch.setenv("LLM_MODEL", "x")
    assert NarratorSettings.from_env() is None
    monkeypatch.setenv("LLM_BASE_URL", "http://127.0.0.1:20128/v1/")
    settings = NarratorSettings.from_env()
    assert settings.base_url == "http://127.0.0.1:20128/v1" and settings.api_key == ""


def test_settings_still_read_old_narrator_names(monkeypatch):
    for name in ("BASE_URL", "MODEL", "API_KEY", "TIMEOUT"):
        monkeypatch.delenv(f"LLM_{name}", raising=False)
    monkeypatch.setenv("NARRATOR_BASE_URL", "http://lama.test/v1")
    monkeypatch.setenv("NARRATOR_MODEL", "model-lama")
    monkeypatch.setenv("NARRATOR_TIMEOUT", "30")
    settings = NarratorSettings.from_env()
    assert (settings.base_url, settings.model, settings.timeout) == ("http://lama.test/v1", "model-lama", 30.0)
    # Nama baru menang bila keduanya diisi
    monkeypatch.setenv("LLM_MODEL", "model-baru")
    assert NarratorSettings.from_env().model == "model-baru"


def test_program_facts_include_options():
    from test_jev_screening import OPT_A, OPT_B
    from src.screening.rule_engine import assess_program

    dossier = _run(
        FakeJev(level_fraction=0.8),
        lambda a: assess_program(a, _clean_submission(), [OPT_A, OPT_B], applied_vacancy_id="OPT-A"),
    )
    facts = build_facts(dossier, OPT_A, build_jev_state(_clean_submission(), include_campus=False))
    assert [o["posisi"] for o in facts["opsi_posisi"]] == [o.position_title for o in dossier.program_options]
    assert "subskor" in facts


def test_api_flow_uses_narrator(monkeypatch):
    from starlette.testclient import TestClient

    from auth_helpers import login_as_hr, login_as_applicant
    from src.api import routes
    from src.api.main import app

    llm = FakeLlm()
    monkeypatch.setattr(routes, "_assessor", JevAssessor(FakeJev(level_fraction=0.9).client(), InMemoryAssessmentStore()))
    monkeypatch.setattr(routes, "_narrator", llm.narrator())
    monkeypatch.setattr(routes, "_narrator_loaded", True)

    with TestClient(app) as api:
        login_as_applicant(api)
        login_as_hr(api)
        app_id = api.post("/api/v1/candidates/submit", json=copy.deepcopy(RAW_FORM)).json()["application_id"]
        dossier = api.get(f"/api/v1/dossiers/{app_id}").json()
    assert dossier["final_score"] == 90
    assert dossier["narrative_source"] == "uji-gemini"
    assert dossier["executive_summary"] == GOOD["ringkasan"]
