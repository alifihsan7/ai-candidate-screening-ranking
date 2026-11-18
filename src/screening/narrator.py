"""
Penulis ringkasan, kelebihan, dan kekurangan dengan model AI generatif (Rule Bagian 1 poin 4).

Pembagian tugas:
- Jev memberi semua angka: skor akhir, subskor, tier kampus, dan penilaian tiap
  kompetensi. Penulis ini tidak menilai dan tidak boleh mengubah angka.
- Model generatif hanya menuliskan ulang temuan yang sudah ada menjadi kalimat
  untuk HR.

Masukan model disusun dari hasil penilaian dan `JevState.data`, yaitu data yang
sudah lolos daftar izin data pribadi. Keluaran dicek sebelum dipakai: bentuk
JSON, panjang, pola kontak, kata yang menyinggung data terlarang (Rule
Bagian 5), dan angka yang tidak ada di masukan. Bila gagal atau tidak lolos,
dossier tetap memakai kalimat susunan kode.

Penyedia diatur lewat environment `NARRATOR_*` (lihat `genai_client`).
"""

from __future__ import annotations

import json
import logging
import re
from typing import Any, Dict, Iterable, List, Optional, Set

import httpx
from pydantic import BaseModel, Field, ValidationError

from src.domain.schemas import CandidateScoreDossier, JobPositionRequirement
from src.screening.genai_client import GenAiClient, GenAiError, GenAiSettings
from src.screening.pii_gate import JevState, find_contact_patterns
from src.screening.rubric import DIMENSIONS

logger = logging.getLogger(__name__)

PROMPT_VERSION = "narasi-v1"

SYSTEM_PROMPT = """Kamu menulis penjelasan hasil penilaian kandidat untuk tim HR, dalam bahasa Indonesia yang ringkas dan netral.

Aturan:
1. Skor dan temuan sudah ditetapkan oleh model penilai. Jangan menilai ulang, jangan mengubah angka, dan jangan menambah angka yang tidak ada di data.
2. Kelebihan hanya boleh diambil dari "temuan_kelebihan", kekurangan hanya dari "temuan_kekurangan". Bila "data_kandidat" memuat bukti yang mendukung sebuah temuan (pengalaman, proyek, keahlian), sebutkan buktinya secara singkat. Jangan mengulang temuan yang sama dalam beberapa butir.
3. Jangan menyebut atau menebak usia, tanggal lahir, jenis kelamin, agama, status pernikahan, penampilan, kontak, atau media sosial.
4. Jangan menyebut nama kandidat. Sebut "kandidat".
5. Jangan memberi rekomendasi terima atau tolak. Keputusan ada di HR.

Balas hanya dengan JSON tanpa teks lain:
{"ringkasan": "2-3 kalimat", "kelebihan": ["..."], "kekurangan": ["..."]}
Kelebihan dan kekurangan masing-masing paling banyak 5 butir, tiap butir satu kalimat."""

# Rule Bagian 5 dan bias umum. Dicocokkan sebagai kata utuh, huruf kecil.
FORBIDDEN_TERMS = [
    "usia", "umur", "tahun lahir", "tanggal lahir", "kelahiran",
    "jenis kelamin", "gender", "pria", "wanita", "laki-laki", "perempuan",
    "agama", "muslim", "islam", "kristen", "katolik", "hindu", "buddha", "konghucu",
    "menikah", "lajang", "berpenampilan", "penampilan", "cantik", "tampan",
    "muda", "tua",
]
_FORBIDDEN_RE = re.compile(r"\b(?:" + "|".join(re.escape(t) for t in FORBIDDEN_TERMS) + r")\b", re.IGNORECASE)
_NUMBER_RE = re.compile(r"\d+(?:[.,]\d+)*")


class NarratorError(RuntimeError):
    """Penulis tidak menghasilkan teks yang dapat dipakai."""


# Nama lama dipertahankan untuk pemanggil yang sudah ada
NarratorSettings = GenAiSettings


class Narrative(BaseModel):
    ringkasan: str = Field(..., min_length=20, max_length=700)
    kelebihan: List[str] = Field(default_factory=list, max_length=5)
    kekurangan: List[str] = Field(default_factory=list, max_length=5)


# ----------------------------------------------------------------------------
# Masukan untuk model
# ----------------------------------------------------------------------------

def _sub_scores(dossier: CandidateScoreDossier) -> Optional[Dict[str, int]]:
    if not dossier.sub_scores:
        return None
    s = dossier.sub_scores
    values = [s.score_skills, s.score_experience, s.score_education, s.score_preference]
    return {label: round(v) for label, v in zip(DIMENSIONS.values(), values)}


def build_facts(
    dossier: CandidateScoreDossier, requirement: JobPositionRequirement, state: JevState
) -> Dict[str, Any]:
    """Bahan tulisan: hasil penilaian dan data kandidat yang sudah lolos daftar izin."""
    facts: Dict[str, Any] = {
        "posisi": requirement.position_title,
        "skor_akhir": dossier.final_score,
        "kategori": dossier.visual_band.value,
        "temuan_kelebihan": dossier.kelebihan,
        "temuan_kekurangan": dossier.kekurangan,
        "persyaratan": {
            "pendidikan_minimum": requirement.required_education_level.value,
            "ipk_minimum": requirement.minimum_gpa,
            "jurusan_direkomendasikan": requirement.recommended_majors,
            "pengalaman_dibutuhkan_bulan": requirement.required_experience_months,
            "kompetensi_kunci": requirement.key_competencies,
            "kualifikasi": requirement.key_qualifications,
            "lokasi": requirement.work_location,
            "model_kerja": requirement.work_model.value,
        },
        "data_kandidat": state.data,
    }
    subs = _sub_scores(dossier)
    if subs:
        facts["subskor"] = subs
    if dossier.program_options:
        facts["catatan"] = (
            "Lowongan program: skor utama adalah skor opsi prioritas 1."
            + (" Subskor adalah rincian opsi utama, bukan dasar skor utama." if subs else "")
        )
        facts["opsi_posisi"] = [
            {
                "posisi": o.position_title,
                "skor": o.score,
                "prioritas": o.priority_level,
                "alasan": o.brief_rationale,
                "skor_85_persen_karena_tidak_dinilai": o.is_fallback_score,
            }
            for o in dossier.program_options
        ]
    return facts


# ----------------------------------------------------------------------------
# Pengecekan keluaran
# ----------------------------------------------------------------------------

def _numbers_in(value: Any) -> Iterable[float]:
    if isinstance(value, bool):
        return
    if isinstance(value, (int, float)):
        yield float(value)
        yield float(round(value))
    elif isinstance(value, str):
        yield from _parse_numbers(value)
    elif isinstance(value, dict):
        for v in value.values():
            yield from _numbers_in(v)
        for k in value:
            yield from _parse_numbers(str(k))
    elif isinstance(value, list):
        for v in value:
            yield from _numbers_in(v)


def _parse_numbers(text: str) -> List[float]:
    out: List[float] = []
    for token in _NUMBER_RE.findall(text):
        if re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+", token):
            out.append(float(re.sub(r"[.,]", "", token)))  # pemisah ribuan
        else:
            try:
                out.append(float(token.replace(",", ".")))
            except ValueError:
                continue
    return out


def _allowed_numbers(facts: Dict[str, Any]) -> Set[float]:
    allowed = set(_numbers_in(facts))
    allowed |= {float(n) for n in range(0, 11)}  # hitungan kecil: "dua dari lima", "4 kriteria", "Tier 1"
    # Bulan dalam tahun (misalnya "40 bulan" ditulis "3 tahun")
    allowed |= {float(int(n // 12)) for n in list(allowed) if n >= 12}
    # Gaji ditulis dalam juta ("Rp9 juta")
    allowed |= {n / 1_000_000 for n in list(allowed) if n >= 1_000_000}
    return allowed


def check_narrative(narrative: Narrative, facts: Dict[str, Any]) -> None:
    texts = [narrative.ringkasan, *narrative.kelebihan, *narrative.kekurangan]
    allowed = _allowed_numbers(facts)
    for text in texts:
        if not text.strip():
            raise NarratorError("Butir kosong")
        if len(text) > 400 and text is not narrative.ringkasan:
            raise NarratorError("Butir terlalu panjang")
        if find_contact_patterns(text):
            raise NarratorError("Memuat pola kontak")
        match = _FORBIDDEN_RE.search(text)
        if match:
            raise NarratorError(f"Menyinggung data terlarang: {match.group(0)}")
        for number in _parse_numbers(text):
            if not any(abs(number - a) < 0.011 for a in allowed):
                raise NarratorError(f"Angka tidak ada di data: {number:g}")


# ----------------------------------------------------------------------------
# Pemanggilan model
# ----------------------------------------------------------------------------

class Narrator:
    def __init__(self, settings: GenAiSettings, transport: Optional[httpx.AsyncBaseTransport] = None) -> None:
        self.settings = settings
        self._client = GenAiClient(settings, transport)

    @property
    def source_label(self) -> str:
        return self.settings.model

    async def write(self, facts: Dict[str, Any]) -> Narrative:
        try:
            raw = await self._client.chat_json(SYSTEM_PROMPT, json.dumps(facts, ensure_ascii=False))
            narrative = Narrative.model_validate(raw)
        except GenAiError as exc:
            raise NarratorError(str(exc)) from exc
        except ValidationError as exc:
            raise NarratorError("ValidationError") from exc
        check_narrative(narrative, facts)
        return narrative


def apply_narrative(dossier: CandidateScoreDossier, narrative: Narrative, source: str) -> CandidateScoreDossier:
    return dossier.model_copy(
        update={
            "executive_summary": narrative.ringkasan.strip(),
            "kelebihan": [k.strip() for k in narrative.kelebihan],
            "kekurangan": [k.strip() for k in narrative.kekurangan],
            "narrative_source": source,
        }
    )


async def narrate(
    narrator: Optional[Narrator],
    dossier: CandidateScoreDossier,
    requirement: JobPositionRequirement,
    state: JevState,
) -> CandidateScoreDossier:
    """Mengganti kalimat susunan kode dengan tulisan model. Gagal = dossier apa adanya."""
    if narrator is None or dossier.final_score is None:
        return dossier
    try:
        narrative = await narrator.write(build_facts(dossier, requirement, state))
    except NarratorError as exc:
        logger.warning("Penulis ringkasan tidak dipakai untuk %s: %s", dossier.application_id, exc)
        return dossier
    return apply_narrative(dossier, narrative, narrator.source_label)
