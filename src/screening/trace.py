"""
Jejak penilaian: jawaban Jev per pertanyaan, disusun supaya HR bisa melihat dasar skor.

Jev hanya menjawab angka (`score`, `choice`, `noul`) beserta sebaran peluangnya; ia tidak menulis
alasan. Jejak ini menampilkan jawaban itu apa adanya, tanpa tambahan penjelasan karangan.
"""

from __future__ import annotations

from typing import Any, Dict, List, Mapping, Optional

from src.domain.schemas import bonus_text
from src.screening.assessment_log import AssessmentRecord
from src.screening.rubric import DIMENSIONS, PROGRAM_FACTORS, normalized

MET_THRESHOLD = 0.6
UNMET_THRESHOLD = 0.4

_CHOICE_LABELS = {
    "tier_1": "Tier 1",
    "tier_2": "Tier 2",
    "tier_3": "Tier 3",
    "di_luar_daftar": "Di luar daftar tier",
}


def _distribution(answer: Mapping[str, Any], legend: Mapping[str, str], labels: Mapping[str, str]) -> List[Dict[str, Any]]:
    probabilities = answer.get("probabilities") or {}
    return [
        {"label": legend.get(key) or labels.get(key) or key, "probability": round(float(p), 3)}
        for key, p in probabilities.items()
    ]


def _score_entry(group: str, key: str, label: str, answer: Mapping[str, Any]) -> Dict[str, Any]:
    legend = {str(k): v for k, v in (answer.get("legend") or {}).items()}
    raw = float(answer.get("score", 0))
    nearest = legend.get(str(int(raw + 0.5)))
    return {
        "key": key,
        "group": group,
        "label": label,
        "kind": "score",
        "percent": round(normalized(answer), 1),
        "level_text": nearest,
        "confidence": answer.get("confidence"),
        "distribution": _distribution(answer, legend, {}),
    }


def _noul_entry(key: str, label: str, answer: Mapping[str, Any]) -> Dict[str, Any]:
    probability = float(answer.get("noul", 0))
    if probability >= MET_THRESHOLD:
        verdict = "Terpenuhi"
    elif probability < UNMET_THRESHOLD:
        verdict = "Belum terlihat bukti"
    else:
        verdict = "Belum pasti"
    return {
        "key": key,
        "group": "persyaratan",
        "label": label,
        "kind": "noul",
        "probability": round(probability, 3),
        "verdict": verdict,
    }


def _choice_entry(group: str, key: str, label: str, answer: Mapping[str, Any], names: Mapping[str, str]) -> Dict[str, Any]:
    picked = str(answer.get("choice", ""))
    return {
        "key": key,
        "group": group,
        "label": label,
        "kind": "choice",
        "choice": names.get(picked, picked),
        "confidence": answer.get("confidence"),
        "distribution": _distribution(answer, {}, names),
    }


def build_trace(record: AssessmentRecord) -> Dict[str, Any]:
    snapshot = record.requirement_snapshot or {}
    competencies = snapshot.get("key_competencies") or []
    qualifications = snapshot.get("key_qualifications") or []
    entries: List[Dict[str, Any]] = []

    for name, answer in record.answers.items():
        kind = answer.get("type")
        if name in DIMENSIONS and kind == "score":
            entries.append(_score_entry("subskor", name, DIMENSIONS[name], answer))
        elif name == "skor_akhir" and kind == "score":
            entries.append(_score_entry("akhir", name, "Kecocokan keseluruhan", answer))
        elif name == "tier_kampus" and kind == "choice":
            entries.append(_choice_entry("kampus", name, "Tier kampus", answer, _CHOICE_LABELS))
        elif name.startswith(("kompetensi_", "kualifikasi_")) and kind == "noul":
            prefix, _, idx = name.partition("_")
            source = competencies if prefix == "kompetensi" else qualifications
            text = source[int(idx)] if idx.isdigit() and int(idx) < len(source) else name
            bonus = bonus_text(str(text)) if prefix == "kualifikasi" else None
            label = (
                f"Nilai tambah: {bonus}"
                if bonus is not None
                else ("Kompetensi kunci: " if prefix == "kompetensi" else "Kualifikasi: ") + str(text)
            )
            entries.append(_noul_entry(name, label, answer))
        elif name in ("faktor_terkuat", "faktor_terlemah") and kind == "choice":
            title = "Faktor paling sesuai" if name == "faktor_terkuat" else "Faktor paling kurang sesuai"
            entries.append(_choice_entry("faktor", name, title, answer, PROGRAM_FACTORS))
        elif kind == "score":
            entries.append(_score_entry("lain", name, name, answer))
        elif kind == "choice":
            entries.append(_choice_entry("lain", name, name, answer, {}))
        elif kind == "noul":
            entries.append(_noul_entry(name, name, answer))

    order = {"akhir": 0, "subskor": 1, "kampus": 2, "persyaratan": 3, "faktor": 4, "lain": 5}
    entries.sort(key=lambda e: order.get(e["group"], 9))
    return {
        "assessment_id": record.assessment_id,
        "created_at": record.created_at.isoformat(),
        "model": record.response_model,
        "rubric_version": record.rubric_version,
        "mode": record.mode,
        "entries": entries,
    }


def pick_record(history: List[AssessmentRecord], assessment_id: Optional[str]) -> Optional[AssessmentRecord]:
    if assessment_id:
        for record in history:
            if record.assessment_id == assessment_id:
                return record
    return history[-1] if history else None
