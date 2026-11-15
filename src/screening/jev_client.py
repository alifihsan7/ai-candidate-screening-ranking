"""
Klien Jev dan penyusun catatan penilaian (PRD S-05, S-06, S-08, S-09, N-04, N-05, N-06).

Belum dipanggil dari API. Mesin lama di `src/domain/evaluator.py` masih yang
menghasilkan skor yang tampil ke HR sampai Tahap 1 selesai.
"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from typing import Any, Dict, Mapping, Optional

from typesafe_sdk import AsyncTypeSafeClient, Question, RetryPolicy, SystemOneResponse, TypeSafeError

from src.domain.schemas import CandidateFormSubmission, JobPositionRequirement
from src.screening.assessment_log import (
    AssessmentMode,
    AssessmentRecord,
    AssessmentStore,
    input_fingerprint,
)
from src.screening.pii_gate import JevState, assert_state_allowed, build_jev_state
from src.screening.rubric import RUBRIC_VERSION, build_hybrid_questions

logger = logging.getLogger(__name__)

MODEL_ENV = "JEV_MODEL"
FLOATING_ALIAS = "jev-latest"


class JevUnavailableError(RuntimeError):
    """Jev gagal menjawab setelah pengulangan. Lamaran tetap "Belum dinilai" (S-08)."""


@dataclass(frozen=True)
class JevSettings:
    model: str
    timeout_seconds: float = 30.0
    max_retries: int = 2

    @classmethod
    def from_env(cls) -> "JevSettings":
        model = os.environ.get(MODEL_ENV, "").strip() or FLOATING_ALIAS
        if model == FLOATING_ALIAS:
            logger.warning(
                "%s belum diisi nama model tetap; memakai alias %s yang bisa berubah (N-04).",
                MODEL_ENV,
                FLOATING_ALIAS,
            )
        return cls(model=model)


def _warn_if_sdk_logs_bodies() -> None:
    # SDK mencatat isi permintaan pada level debug (N-06).
    if logging.getLogger("typesafe_sdk").isEnabledFor(logging.DEBUG):
        logger.warning("Logger typesafe_sdk berada di level DEBUG; isi formulir kandidat akan masuk log.")


def _question_payload(questions: Mapping[str, Question]) -> Dict[str, Any]:
    return {
        name: q.model_dump(mode="json") if hasattr(q, "model_dump") else dict(q)
        for name, q in sorted(questions.items())
    }


class JevClient:
    """Pembungkus tipis `AsyncTypeSafeClient` yang hanya menerima `JevState`."""

    def __init__(self, sdk_client: AsyncTypeSafeClient, settings: JevSettings) -> None:
        self._sdk = sdk_client
        self.settings = settings
        _warn_if_sdk_logs_bodies()

    @classmethod
    def from_env(cls, **sdk_kwargs: Any) -> "JevClient":
        """Kunci API dibaca SDK dari `TYPESAFE_API_KEY` (N-05)."""
        settings = JevSettings.from_env()
        sdk = AsyncTypeSafeClient(
            model=settings.model,
            timeout=settings.timeout_seconds,
            retry=RetryPolicy(max_retries=settings.max_retries),
            **sdk_kwargs,
        )
        return cls(sdk, settings)

    async def aclose(self) -> None:
        await self._sdk.aclose()

    async def ask(self, state: JevState, questions: Mapping[str, Question]) -> SystemOneResponse:
        if not isinstance(state, JevState):
            raise TypeError("state wajib berupa JevState dari build_jev_state().")
        # Pemeriksaan ulang tepat sebelum dikirim, kalau-kalau data diubah setelah dibuat.
        assert_state_allowed(state.data)
        try:
            return await self._sdk.system_one(
                state=state.data,
                questions=dict(questions),
                model=self.settings.model,
            )
        except TypeSafeError as exc:
            raise JevUnavailableError(f"Jev gagal menjawab: {type(exc).__name__}") from exc


class JevAssessor:
    """Menjalankan satu penilaian kandidat–posisi dan mencatatnya."""

    def __init__(self, client: JevClient, store: AssessmentStore, rubric_version: str = RUBRIC_VERSION) -> None:
        self._client = client
        self._store = store
        self._rubric_version = rubric_version

    async def assess(
        self,
        submission: CandidateFormSubmission,
        requirement: JobPositionRequirement,
        *,
        fresh_graduate_path: bool = False,
        mode: AssessmentMode = "hybrid",
        force: bool = False,
    ) -> AssessmentRecord:
        """Mengembalikan catatan tersimpan bila masukan sama (S-06), kecuali `force` (penilaian ulang HR)."""
        state = build_jev_state(submission)
        questions = build_hybrid_questions(
            requirement,
            experience_count=len(submission.experiences),
            fresh_graduate_path=fresh_graduate_path,
        )
        requirement_snapshot = requirement.model_dump(mode="json")
        fingerprint = input_fingerprint(
            state=state.data,
            questions=_question_payload(questions),
            requirement=requirement_snapshot,
            requested_model=self._client.settings.model,
            rubric_version=self._rubric_version,
            mode=mode,
        )

        if not force:
            cached = self._store.find_by_fingerprint(fingerprint)
            if cached is not None:
                logger.info("Penilaian %s memakai catatan tersimpan %s", submission.application_id, cached.assessment_id)
                return cached

        response = await self._client.ask(state, questions)
        record = AssessmentRecord(
            application_id=submission.application_id,
            vacancy_id=requirement.vacancy_id,
            mode=mode,
            requested_model=self._client.settings.model,
            response_model=response.model,
            rubric_version=self._rubric_version,
            requirement_snapshot=requirement_snapshot,
            input_fingerprint=fingerprint,
            answers={name: answer.model_dump(mode="json") for name, answer in response.answers.items()},
            input_tokens=response.usage.input_tokens,
            output_tokens=response.usage.output_tokens,
        )
        self._store.save(record)
        logger.info("Penilaian %s tersimpan sebagai %s", submission.application_id, record.assessment_id)
        return record


def default_assessor(store: AssessmentStore, client: Optional[JevClient] = None) -> JevAssessor:
    return JevAssessor(client or JevClient.from_env(), store)
