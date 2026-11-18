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

import html
import json
import logging
import os
import re
import time
import unicodedata
from collections import Counter
from datetime import date
from difflib import SequenceMatcher
from dataclasses import replace
from typing import Any, Dict, List, Optional

import httpx

from src.domain.schemas import EducationLevel, LanguageTestType
from src.ingestion.cv_parser import _nice_case, months_between
from src.screening.genai_client import CircuitBreaker, GenAiClient, GenAiError, GenAiSettings
from src.screening.pii_gate import JevState, build_cv_text_state

logger = logging.getLogger(__name__)

PROMPT_VERSION = "ekstraksi-cv-v2"
EXTRACT_TIMEOUT_SECONDS = 30.0

# Nama bagian dari `split_sections` -> kunci potongan teks yang dikirim
# Bersama untuk semua permintaan ekstraksi di proses ini
EXTRACT_BREAKER = CircuitBreaker(cooldown=120.0)

LANGUAGE_TEST_LINE = re.compile(r"\b(?:toefl|ielts|toeic)\b", re.IGNORECASE)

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
5. "uraian" disalin dari SEMUA teks tanggung jawab dan pencapaian pekerjaan itu (paragraf pengantar dan setiap butir), tanpa nomor butir; gabungkan dengan "; ".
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


def _similar(a: str, b: str) -> bool:
    """Toleransi salah ketik dan salah baca OCR untuk kata yang cukup panjang."""
    if a == b:
        return True
    if min(len(a), len(b)) < 4 or a.isdigit() or b.isdigit():
        return False
    return SequenceMatcher(None, a, b).ratio() >= 0.8


class Grounding:
    """Memeriksa bahwa nilai dari model tertulis di teks CV yang dikirim.

    `dropped` menghitung nilai yang dibuang per kolom (tanpa isi), untuk log.
    """

    def __init__(self, state: JevState) -> None:
        self.source = html.unescape(" ".join(str(v) for v in state.data.values()))
        self.norm = f" {_norm(self.source)} "
        self.source_tokens = self.norm.split()
        self.tokens = set(self.source_tokens)
        self.dropped: Counter = Counter()

    def _reject(self, field: str):
        self.dropped[field] += 1

    def _window_match(self, words: List[str]) -> bool:
        n = len(words)
        if n == 0 or n > 15:
            return False
        src = self.source_tokens
        for i in range(len(src) - n + 1):
            if all(_similar(w, src[i + j]) for j, w in enumerate(words)):
                return True
        return False

    def text(self, value: Any, field: str = "") -> str:
        """Nilai bila tertulis di teks CV (boleh beda tanda baca atau salah ketik kecil), selain itu ""."""
        if not isinstance(value, str) or not value.strip():
            return ""
        cleaned = value.strip()
        n = _norm(cleaned)
        if not n or "dihapus" in n:
            self._reject(field)
            return ""
        if f" {n} " in self.norm or self._window_match(n.split()):
            return cleaned
        self._reject(field)
        return ""

    def description(self, value: Any, field: str = "") -> str:
        """Uraian boleh digabung dari beberapa butir: minimal 85% katanya ada di teks CV."""
        if not isinstance(value, str) or not value.strip():
            return ""
        words = _norm(value).split()
        if not words or "dihapus" in words:
            self._reject(field)
            return ""
        covered = sum(1 for w in words if w in self.tokens or any(_similar(w, t) for t in self.tokens if t[:1] == w[:1]))
        if covered / len(words) >= 0.85:
            return value.strip()
        self._reject(field)
        return ""

    def number(self, value: Any, *, low: float, high: float, field: str = "") -> Optional[float]:
        if value is None or value == "":
            return None
        if isinstance(value, str):
            try:
                value = float(value.replace(",", "."))
            except ValueError:
                self._reject(field)
                return None
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not low <= value <= high:
            self._reject(field)
            return None
        variants = {f"{value:g}", f"{value:.2f}", f"{value:.1f}"}
        variants |= {v.replace(".", ",") for v in variants}
        for v in variants:
            if re.search(rf"(?<![\d.,]){re.escape(v)}(?![\d])", self.source):
                return float(value)
        self._reject(field)
        return None

    def duration(self, start: Any, end: Any, today: date, field: str = "") -> Optional[int]:
        """Durasi dari tanggal yang disalin model. Tahun-tahunnya wajib tertulis di CV."""
        if not isinstance(start, str) or not isinstance(end, str) or not start.strip() or not end.strip():
            return None
        years = re.findall(r"(?:19|20)\d{2}", f"{start} {end}")
        if not years or any(y not in self.source for y in years):
            self._reject(field)
            return None
        months = months_between(start.strip(), end.strip(), today)
        if months is None:
            self._reject(field)
        return months


def grounded_sections(
    raw: Dict[str, Any], state: JevState, today: Optional[date] = None, report: Optional[Counter] = None
) -> Dict[str, Any]:
    """Bagian formulir dari jawaban model, hanya dengan nilai yang terbukti ada di teks CV."""
    g = Grounding(state)
    today = today or date.today()
    out: Dict[str, Any] = {}

    educations = []
    for item in raw.get("pendidikan") or []:
        if not isinstance(item, dict):
            continue
        level = item.get("jenjang") if item.get("jenjang") in DEGREE_VALUES else ""
        gpa = g.number(item.get("ipk"), low=0.0, high=4.0, field="ipk")
        year = g.number(item.get("tahun_lulus"), low=1950, high=today.year + 6, field="tahun_lulus")
        edu = {
            "institution_name": _nice_case(g.text(item.get("kampus"), "kampus")),
            "degree_level": level,
            "major": _nice_case(g.text(item.get("jurusan"), "jurusan")),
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
            "company_name": _nice_case(g.text(item.get("perusahaan"), "perusahaan")),
            "job_title": _nice_case(g.text(item.get("jabatan"), "jabatan")),
            "duration_months": g.duration(item.get("mulai"), item.get("selesai"), today, "durasi"),
            "job_scope_description": g.description(item.get("uraian"), "uraian"),
        }
        if exp["company_name"] or exp["job_title"]:
            experiences.append(exp)
    if experiences:
        out["experiences"] = experiences

    portfolios = []
    for item in raw.get("proyek") or []:
        if not isinstance(item, dict):
            continue
        name = g.text(item.get("nama"), "proyek")
        if not name:
            continue
        portfolios.append(
            {
                "project_name": _nice_case(name),
                "role_description": g.description(item.get("peran"), "peran_proyek"),
                "technologies_used": [t for t in (g.text(x, "teknologi") for x in item.get("teknologi") or []) if t][:15],
                "project_url": None,
            }
        )
    if portfolios:
        out["portfolios"] = portfolios

    skills: List[str] = []
    seen = set()
    for value in raw.get("keahlian") or []:
        skill = g.text(value, "keahlian")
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
            g._reject("bahasa")
            continue
        score = g.number(item.get("skor"), low=0.0, high=990.0, field="skor_bahasa")
        if score is not None:
            languages.append({"test_type": test, "score": score})
    if languages:
        out["languages"] = languages

    if report is not None:
        report.update(g.dropped)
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


def _fill_from_code(model_entries: List[Dict[str, Any]], code_entries: List[Dict[str, Any]], keys) -> List[Dict[str, Any]]:
    """Kolom yang kosong di jawaban model diisi dari entri pembaca kode yang sama (juga terbukti di CV)."""
    filled = []
    for entry in model_entries:
        match = None
        for code in code_entries:
            if any(_norm(entry.get(k) or "") and _norm(entry.get(k) or "") == _norm(code.get(k) or "") for k in keys):
                match = code
                break
        if match:
            entry = {k: (v if v not in (None, "") else match.get(k, v)) for k, v in entry.items()}
        filled.append(entry)
    return filled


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
    for section, keys in (("experiences", ("company_name", "job_title")), ("educations", ("institution_name",))):
        if section in sections:
            sections = {**sections, section: _fill_from_code(sections[section], draft.get(section) or [], keys)}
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
    name_terms = (draft.get("full_name") or "").split()
    targeted = {SECTION_MAP[k]: v for k, v in cv_sections.items() if k in SECTION_MAP}
    # Baris skor tes bahasa bisa berada di bagian yang tidak dikirim (misalnya
    # "Seminar & Training" yang tergabung ke organisasi); kirim barisnya saja.
    language_lines = [
        ln for k, v in cv_sections.items() if k not in SECTION_MAP and k != "contact"
        for ln in v.splitlines() if LANGUAGE_TEST_LINE.search(ln)
    ]
    if targeted and language_lines:
        targeted["bahasa"] = "\n".join(filter(None, [targeted.get("bahasa", ""), *language_lines]))
    if targeted:
        state = build_cv_text_state(targeted, remove_terms=name_terms)
    else:
        # Tidak ada judul bagian yang dikenali: kirim seluruh teks setelah disaring
        # ketat (kontak, nama, alamat, tanggal lengkap, baris data terlarang dibuang).
        whole = "\n".join(v for k, v in cv_sections.items() if k not in ("contact",))
        state = build_cv_text_state({"teks_cv": whole}, remove_terms=name_terms)
    if not state.data:
        logger.info("Ekstraksi CV AI generatif dilewati: tidak ada teks yang boleh dikirim")
        return draft
    client = GenAiClient(settings.with_timeout(EXTRACT_TIMEOUT_SECONDS), transport, breaker=EXTRACT_BREAKER)
    started = time.monotonic()
    try:
        raw = await client.chat_json(SYSTEM_PROMPT, json.dumps(state.data, ensure_ascii=False), temperature=0.0)
    except GenAiError as exc:
        logger.warning("Ekstraksi CV dengan AI generatif gagal (%.1f dtk): %s", time.monotonic() - started, exc)
        return draft
    dropped: Counter = Counter()
    sections = grounded_sections(raw, state, today, report=dropped)
    # Hanya nama bagian dan jumlah; isi CV tidak dicatat
    logger.info(
        "Ekstraksi CV AI generatif %.1f dtk: dikirim %s, terisi %s, dibuang karena tidak ada di CV %s",
        time.monotonic() - started,
        sorted(state.data),
        {k: len(v) for k, v in sections.items()},
        dict(dropped),
    )
    return merge_into_draft(draft, sections)
