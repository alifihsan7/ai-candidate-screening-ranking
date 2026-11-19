"""
Pengecekan isian hasil ekstraksi CV dengan Jev.

Kode membaca CV dan mengambil nilai kolom. Jev dipakai untuk keputusan yang
butuh pemahaman makna dan tidak bisa dijawab aturan tetap:

- apakah tiap entri pengalaman benar pengalaman kerja (bukan organisasi,
  proyek, atau pendidikan) -> `noul`, hasilnya catatan untuk kandidat;
- jenjang tiap entri pendidikan -> `choice`, dipakai bila Jev yakin.

Data yang dikirim melewati gerbang data pribadi (`build_extraction_state`).
Bila Jev gagal, draf tetap dipakai apa adanya.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List

from typesafe_sdk import Choice, Noul, NoulCriteria, Question

from src.screening.jev_client import JevClient, JevUnavailableError
from src.screening.pii_gate import build_extraction_state

logger = logging.getLogger(__name__)

NOT_WORK_THRESHOLD = 0.5
DEGREE_CONFIDENCE = 0.6

DEGREE_LABELS = {
    "sma_smk": ("SMA/SMK", "SMA, SMK, MA, atau sekolah menengah sederajat (termasuk vocational high school)."),
    "d3": ("D3", "Diploma tiga / ahli madya."),
    "d4_s1": ("D4/S1", "Sarjana atau sarjana terapan (D4, S1, bachelor, applied science)."),
    "s2": ("S2", "Magister / master."),
    "s3": ("S3", "Doktor / PhD."),
}

WORK_CRITERIA = NoulCriteria(
    true="Entri adalah pekerjaan nyata untuk pemberi kerja atau klien: karyawan, magang, freelance, atau kontrak.",
    false="Entri adalah pendidikan, proyek kuliah atau pribadi, organisasi, kepanitiaan, atau kegiatan sukarela.",
)


def build_questions(experience_count: int, education_count: int) -> Dict[str, Question]:
    questions: Dict[str, Question] = {}
    for i in range(experience_count):
        questions[f"kerja_{i}"] = Noul(
            instructions=f"Apakah entri ke-{i + 1} di daftar 'pengalaman' adalah pengalaman kerja profesional?",
            criteria=WORK_CRITERIA,
        )
    for i in range(education_count):
        questions[f"jenjang_{i}"] = Choice(
            instructions=f"Apa jenjang pendidikan entri ke-{i + 1} di daftar 'pendidikan'?",
            criteria={key: desc for key, (_, desc) in DEGREE_LABELS.items()},
        )
    return questions


async def check_draft_with_jev(draft: Dict[str, Any], client: JevClient) -> None:
    """Memperbarui `draft` di tempat: jenjang pendidikan dan catatan untuk kandidat."""
    experiences: List[Dict[str, Any]] = draft.get("experiences", [])
    education_sources: List[str] = draft.get("_education_sources", [])
    if not experiences and not education_sources:
        return

    state = build_extraction_state(
        experiences,
        education_sources,
        remove_terms=(draft.get("full_name") or "").split(),
    )
    try:
        response = await client.ask(state, build_questions(len(experiences), len(education_sources)))
    except JevUnavailableError as exc:
        logger.error("Pengecekan Jev untuk draf CV gagal: %s; penyebab: %s", exc, exc.__cause__)
        return
    usage = getattr(response, "usage", None)
    if usage is not None:
        logger.info("Token Jev pengecekan draf CV: masuk %d, keluar %d", usage.input_tokens, usage.output_tokens)

    notes: List[str] = draft.setdefault("autofill_notes", [])
    for i, exp in enumerate(experiences):
        answer = response.nouls.get(f"kerja_{i}")
        if answer is not None and answer.noul < NOT_WORK_THRESHOLD:
            label = exp.get("job_title") or f"ke-{i + 1}"
            notes.append(
                f"Pengalaman \"{label}\" kemungkinan bukan pengalaman kerja (misalnya organisasi, proyek, "
                "atau pendidikan). Periksa kembali, dan hapus bila memang bukan pekerjaan."
            )

    educations: List[Dict[str, Any]] = draft.get("educations", [])
    for i in range(min(len(educations), len(education_sources))):
        answer = response.choices.get(f"jenjang_{i}")
        if answer is None or answer.confidence < DEGREE_CONFIDENCE or answer.choice not in DEGREE_LABELS:
            continue
        level = DEGREE_LABELS[answer.choice][0]
        if educations[i].get("degree_level") != level:
            educations[i]["degree_level"] = level
        path = f"educations.{i}.degree_level"
        if path not in draft.setdefault("autofilled_fields", []):
            draft["autofilled_fields"].append(path)
