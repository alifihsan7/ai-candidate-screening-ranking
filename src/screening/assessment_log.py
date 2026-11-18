"""
Catatan penilaian (PRD S-05, S-06, H-04).

Setiap panggilan Jev menghasilkan satu `AssessmentRecord` yang tidak diubah lagi.
Penilaian ulang menambah catatan baru; catatan lama tetap ada sebagai riwayat.
Catatan menyimpan sidik data masukan, bukan data kandidat itu sendiri.
"""

from __future__ import annotations

import hashlib
import json
import threading
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Literal, Optional, Protocol

from pydantic import BaseModel, ConfigDict, Field

AssessmentMode = Literal["rule_single", "rule_program_option", "rule_program_detail"]


def input_fingerprint(
    *,
    state: Dict[str, Any],
    questions: Dict[str, Any],
    requirement: Dict[str, Any],
    requested_model: str,
    rubric_version: str,
    mode: AssessmentMode,
) -> str:
    """SHA-256 dari semua hal yang menentukan jawaban Jev, dalam bentuk JSON kanonik."""
    canonical = json.dumps(
        {
            "state": state,
            "questions": questions,
            "requirement": requirement,
            "model": requested_model,
            "rubric_version": rubric_version,
            "mode": mode,
        },
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
        default=str,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


class AssessmentRecord(BaseModel):
    model_config = ConfigDict(frozen=True)

    assessment_id: str = Field(default_factory=lambda: f"ASM-{uuid.uuid4().hex[:12].upper()}")
    application_id: str
    vacancy_id: str
    mode: AssessmentMode
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    requested_model: str
    response_model: str = Field(..., description="Nama model yang benar-benar dipakai, dari jawaban Jev")
    rubric_version: str
    requirement_snapshot: Dict[str, Any]
    input_fingerprint: str
    answers: Dict[str, Dict[str, Any]] = Field(..., description="Seluruh jawaban Jev per pertanyaan")
    input_tokens: Optional[int] = None
    output_tokens: Optional[int] = None
    computed: Optional[Dict[str, Any]] = Field(
        default=None, description="Hasil hitung kode (subskor, skor akhir); diisi oleh mesin hybrid"
    )


class AssessmentStore(Protocol):
    def find_by_fingerprint(self, fingerprint: str) -> Optional[AssessmentRecord]: ...
    def save(self, record: AssessmentRecord) -> None: ...
    def history(self, application_id: str) -> List[AssessmentRecord]: ...


class InMemoryAssessmentStore:
    """Penyimpanan sementara sampai basis data tersedia (N-01). Hanya menambah, tidak menimpa."""

    def __init__(self) -> None:
        self._records: List[AssessmentRecord] = []
        self._lock = threading.Lock()

    def find_by_fingerprint(self, fingerprint: str) -> Optional[AssessmentRecord]:
        with self._lock:
            for record in reversed(self._records):
                if record.input_fingerprint == fingerprint:
                    return record
        return None

    def save(self, record: AssessmentRecord) -> None:
        with self._lock:
            self._records.append(record)

    def history(self, application_id: str) -> List[AssessmentRecord]:
        with self._lock:
            return [r for r in self._records if r.application_id == application_id]
