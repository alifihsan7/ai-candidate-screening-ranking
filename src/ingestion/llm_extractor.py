"""
Pengisian formulir dari teks CV dengan model AI generatif.

Alur:
1. Docling/OCR mengubah berkas menjadi teks, lalu kode memecahnya per bagian.
2. Data diri (nama, email, HP) tetap diambil kode dan tidak dikirim.
3. Hanya bagian pengalaman, pendidikan, keahlian, sertifikat, bahasa, dan proyek
   yang dikirim, setelah dibersihkan dari kontak, nama kandidat, dan baris data
   terlarang (`build_cv_text_state`).
4. Model menjawab JSON berbentuk isian formulir.
5. Setiap nilai dicek ada di teks CV (G-02: tidak boleh ada data karangan).
   Nilai yang tidak ditemukan dikosongkan; entri tanpa nilai yang terbukti dibuang.
6. Hasil menggantikan bagian yang sama dari pembaca kode. Bila model gagal atau
   tidak menghasilkan apa pun untuk suatu bagian, hasil pembaca kode dipakai.

Kandidat tetap meninjau semua isian sebelum mengirim (Rule Bagian 1 poin 3).
"""

from __future__ import annotations

import json
import logging
import os
import re
import unicodedata
from datetime import date
from dataclasses import replace
from typing import Any, Dict, List, Optional

import httpx

from src.domain.schemas import EducationLevel, LanguageTestType
from src.ingestion.cv_parser import _nice_case, months_between
from src.screening.genai_client import GenAiClient, GenAiError, GenAiSettings
from src.screening.pii_gate import JevState, build_cv_text_state

logger = logging.getLogger(__name__)

PROMPT_VERSION = "ekstraksi-cv-v1"
EXTRACT_TIMEOUT_SECONDS = 45.0

# Nama bagian dari `split_sections` -> kunci potongan teks yang dikirim
SECTION_MAP = {
    "experience": "pengalaman",
    "education": "pendidikan",
    "skills": "keahlian",
    "certificate": "sertifikat",
    "language": "bahasa",
    "project": "proyek",
}

DEGREE_VALUES = [level.value for level in EducationLevel if level is not EducationLevel.ALL]
LANGUAGE_VALUES = [t.value for t in LanguageTestType if t is not LanguageTestType.OTHER]

SYSTEM_PROMPT = f"""Kamu mengisi formulir lamaran kerja dari potongan teks CV. Teks dikelompokkan per bagian CV.

Aturan:
1. Salin nilai persis seperti tertulis di teks. Jangan menerjemahkan, merangkum nama, atau menebak.
2. Bila suatu nilai tidak ada di teks, isi "" atau null. Jangan mengarang.
3. Pengalaman kerja hanya pekerjaan nyata (karyawan, magang, freelance, kontrak). Organisasi, kepanitiaan, dan proyek kuliah bukan pengalaman kerja.
4. "mulai" dan "selesai" disalin persis dari teks, misalnya "Jan 2020", "03/2021", "2019", atau "Present".
5. "uraian" disalin dari teks tanggung jawab pekerjaan itu; gabungkan butir dengan "; ".
6. "jenjang" pilih salah satu: {", ".join(DEGREE_VALUES)}, atau "" bila tidak jelas. Sarjana/Bachelor = D4/S1, Diploma 3/Ahli Madya = D3, Master/Magister = S2.
7. "jenis_tes" pilih salah satu: {", ".join(LANGUAGE_VALUES)}.

Balas hanya JSON tanpa teks lain:
{{"pendidikan": [{{"kampus": "", "jenjang": "", "jurusan": "", "ipk": null, "tahun_lulus": null}}],
 "pengalaman": [{{"perusahaan": "", "jabatan": "", "mulai": "", "selesai": "", "uraian": ""}}],
 "proyek": [{{"nama": "", "peran": "", "teknologi": [""]}}],
 "keahlian": [""],
 "bahasa": [{{"jenis_tes": "", "skor": null}}]}}"""


def cv_llm_enabled() -> bool:
    return os.environ.get("CV_EXTRACTOR_LLM", "1").strip().lower() not in ("0", "false", "off", "no")


def extractor_settings() -> Optional[GenAiSettings]:
    """Penyedia sama dengan penulis ringkasan; `CV_EXTRACTOR_MODEL` boleh memilih model lain.

    Kandidat menunggu hasil ekstraksi, jadi model yang lebih cepat (misalnya
    varian berpikir rendah) lebih cocok di sini.
    """
    settings = GenAiSettings.from_env()
    if settings is None or not cv_llm_enabled():
        return None
    model = os.environ.get("CV_EXTRACTOR_MODEL", "").strip()
    return replace(settings, model=model) if model else settings


# ----------------------------------------------------------------------------
# Pengecekan: nilai harus ada di teks CV
# ----------------------------------------------------------------------------

def _norm(text: str) -> str:
    text = unicodedata.normalize("NFKC", text or "").lower()
    text = re.sub(r"[^\w]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


class Grounding:
    def __init__(self, state: JevState) -> None:
        self.source = " ".join(str(v) for v in state.data.values())
        self.norm = f" {_norm(self.source)} "
        self.tokens = set(self.norm.split())

    def text(self, value: Any) -> str:
        """Nilai bila tertulis di teks CV, selain itu ""."""
        if not isinstance(value, str):
            return ""
        cleaned = value.strip()
        n = _norm(cleaned)
        if not n or "dihapus" in n:
            return ""
        return cleaned if f" {n} " in self.norm else ""

    def description(self, value: Any) -> str:
        """Uraian boleh digabung dari beberapa butir: minimal 90% katanya ada di teks CV."""
        if not isinstance(value, str) or not value.strip():
            return ""
        words = _norm(value).split()
        if not words or "dihapus" in words:
            return ""
        covered = sum(1 for w in words if w in self.tokens)
        return value.strip() if covered / len(words) >= 0.9 else ""

    def number(self, value: Any, *, low: float, high: float) -> Optional[float]:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return None
        if not low <= value <= high:
            return None
        variants = {f"{value:g}", f"{value:.2f}", f"{value:.1f}"}
        variants |= {v.replace(".", ",") for v in variants}
        for v in variants:
            if re.search(rf"(?<![\d.,]){re.escape(v)}(?![\d])", self.source):
                return float(value)
        return None


def _duration(start: Any, end: Any, grounding: Grounding, today: date) -> Optional[int]:
    start_text, end_text = grounding.text(start), grounding.text(end)
    if not start_text or not end_text:
        return None
    return months_between(start_text, end_text, today)


def grounded_sections(raw: Dict[str, Any], state: JevState, today: Optional[date] = None) -> Dict[str, Any]:
    """Bagian formulir dari jawaban model, hanya dengan nilai yang terbukti ada di teks CV."""
    g = Grounding(state)
    today = today or date.today()
    out: Dict[str, Any] = {}

    educations = []
    for item in raw.get("pendidikan") or []:
        if not isinstance(item, dict):
            continue
        level = item.get("jenjang") if item.get("jenjang") in DEGREE_VALUES else ""
        gpa = g.number(item.get("ipk"), low=0.0, high=4.0)
        year = g.number(item.get("tahun_lulus"), low=1950, high=today.year + 6)
        edu = {
            "institution_name": _nice_case(g.text(item.get("kampus"))),
            "degree_level": level,
            "major": _nice_case(g.text(item.get("jurusan"))),
            "gpa": gpa,
            "graduation_year": int(year) if year is not None else None,
        }
        if edu["institution_name"] or edu["major"]:
            educations.append(edu)
    if educations:
        out["educations"] = educations

    experiences = []
    for item in raw.get("pengalaman") or []:
        if not isinstance(item, dict):
            continue
        exp = {
            "company_name": _nice_case(g.text(item.get("perusahaan"))),
            "job_title": _nice_case(g.text(item.get("jabatan"))),
            "duration_months": _duration(item.get("mulai"), item.get("selesai"), g, today),
            "job_scope_description": g.description(item.get("uraian")),
        }
        if exp["company_name"] or exp["job_title"]:
            experiences.append(exp)
    if experiences:
        out["experiences"] = experiences

    portfolios = []
    for item in raw.get("proyek") or []:
        if not isinstance(item, dict):
            continue
        name = g.text(item.get("nama"))
        if not name:
            continue
        portfolios.append(
            {
                "project_name": _nice_case(name),
                "role_description": g.description(item.get("peran")),
                "technologies_used": [t for t in (g.text(x) for x in item.get("teknologi") or []) if t][:15],
                "project_url": None,
            }
        )
    if portfolios:
        out["portfolios"] = portfolios

    skills: List[str] = []
    seen = set()
    for value in raw.get("keahlian") or []:
        skill = g.text(value)
        if skill and len(skill) <= 60 and skill.lower() not in seen:
            seen.add(skill.lower())
            skills.append(skill)
    if skills:
        out["skills"] = skills[:30]

    languages = []
    for item in raw.get("bahasa") or []:
        if not isinstance(item, dict) or item.get("jenis_tes") not in LANGUAGE_VALUES:
            continue
        test = item["jenis_tes"]
        if test.split("_")[0].lower() not in g.norm:
            continue
        score = g.number(item.get("skor"), low=0.0, high=990.0)
        if score is not None:
            languages.append({"test_type": test, "score": score})
    if languages:
        out["languages"] = languages

    return out


# ----------------------------------------------------------------------------
# Penggabungan dengan draf pembaca kode
# ----------------------------------------------------------------------------

def _filled_paths(section: str, entries: Any) -> List[str]:
    if section != "educations":
        return [section] if entries else []
    paths = []
    for i, edu in enumerate(entries):
        for key, value in edu.items():
            if value not in (None, ""):
                paths.append(f"educations.{i}.{key}")
    return paths


def merge_into_draft(draft: Dict[str, Any], sections: Dict[str, Any]) -> Dict[str, Any]:
    if not sections:
        return draft
    found: List[str] = draft.setdefault("autofilled_fields", [])
    if "skills" in sections:
        # Keahlian dari pembaca kode juga tertulis di CV; gabungkan tanpa duplikat
        merged = list(sections["skills"])
        seen = {s.lower() for s in merged}
        for skill in draft.get("skills") or []:
            if skill.lower() not in seen:
                seen.add(skill.lower())
                merged.append(skill)
        sections = {**sections, "skills": merged[:30]}
    for section, entries in sections.items():
        prefix = f"{section}."
        found[:] = [p for p in found if p != section and not p.startswith(prefix)]
        found.extend(_filled_paths(section, entries))
        draft[section] = entries
    if "educations" in sections:
        # Jenjang sudah dipilih model; teks asal per entri pembaca kode tidak lagi sejajar
        draft["_education_sources"] = []
    draft["_extracted_by"] = "genai"
    return draft


async def extract_with_genai(
    cv_sections: Dict[str, str],
    draft: Dict[str, Any],
    settings: GenAiSettings,
    *,
    transport: Optional[httpx.AsyncBaseTransport] = None,
    today: Optional[date] = None,
) -> Dict[str, Any]:
    """Memperbarui draf dengan hasil model. Gagal = draf pembaca kode apa adanya."""
    state = build_cv_text_state(
        {SECTION_MAP[k]: v for k, v in cv_sections.items() if k in SECTION_MAP},
        remove_terms=(draft.get("full_name") or "").split(),
    )
    if not state.data:
        return draft
    client = GenAiClient(settings.with_timeout(EXTRACT_TIMEOUT_SECONDS), transport)
    try:
        raw = await client.chat_json(SYSTEM_PROMPT, json.dumps(state.data, ensure_ascii=False), temperature=0.0)
    except GenAiError as exc:
        logger.warning("Ekstraksi CV dengan AI generatif gagal: %s", exc)
        return draft
    sections = grounded_sections(raw, state, today)
    logger.info("Ekstraksi CV AI generatif: bagian %s", sorted(sections))
    return merge_into_draft(draft, sections)
