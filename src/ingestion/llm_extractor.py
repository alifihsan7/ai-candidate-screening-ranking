"""
Pengisian formulir dari teks CV dengan model AI generatif.

Alur:
1. Docling/OCR mengubah berkas menjadi teks, lalu kode memecahnya per bagian.
2. Data diri (nama, email, HP) tetap diambil kode dan tidak dikirim.
3. Bagian pengalaman, pendidikan, keahlian, sertifikat, bahasa, dan proyek dikirim
   berlabel; sisa teks (kepala, profil, organisasi, bagian yang judulnya tidak
   dikenali) ikut sebagai "teks_cv". Bagian kontak tidak dikirim. Semua dibersihkan
   dulu dari kontak, nama kandidat, alamat, usia, dan baris data terlarang
   (`build_cv_text_state`).
4. Model menjawab JSON berbentuk isian formulir.
5. Setiap nilai dicek ada di teks CV (G-02: tidak boleh ada data karangan).
   Nilai yang tidak ditemukan dikosongkan; entri tanpa nilai yang terbukti dibuang.
6. Hasil menggantikan bagian yang sama dari pembaca kode, tanpa dicampur. Bila model
   gagal atau tidak menghasilkan apa pun untuk suatu bagian, hasil pembaca kode dipakai.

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
from typing import Any, Collection, Dict, List, Optional

import httpx

from src.domain.schemas import EducationLevel, LanguageTestType
from src.ingestion.cv_parser import (
    MAX_SKILLS,
    COMPANY_MARKERS,
    DATE_RANGE_RE,
    _TITLE_WORDS,
    _nice_case,
    _parse_date,
    fix_month_typos,
    is_skill_item,
    months_between,
    social_handles,
    split_skill_list,
    split_title_company,
    strip_company_location,
)
from src.screening.genai_client import CircuitBreaker, GenAiClient, GenAiError, GenAiSettings
from src.screening.pii_gate import JevState, build_cv_text_state

logger = logging.getLogger(__name__)

PROMPT_VERSION = "ekstraksi-cv-v5"


def _extract_timeout() -> float:
    """Batas waktu ekstraksi, terpisah dari LLM_TIMEOUT penulis ringkasan.

    Uji 19 CV asli (Desember 2026): GPT 6.1 Sol butuh 13–79 detik per CV, 6 dari 19 lewat 30 detik.
    CV yang lewat batas jatuh ke pembaca kode, yang sering menaruh perusahaan di kolom jabatan.
    """
    try:
        value = float(os.environ.get("CV_EXTRACTOR_TIMEOUT", "") or 100)
    except ValueError:
        value = 100.0
    return value if value > 0 else 100.0


EXTRACT_TIMEOUT_SECONDS = _extract_timeout()

# Nama bagian dari `split_sections` -> kunci potongan teks yang dikirim
# Bersama untuk semua permintaan ekstraksi di proses ini
EXTRACT_BREAKER = CircuitBreaker(cooldown=120.0, timeout_threshold=2)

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
OTHER_LANGUAGE = LanguageTestType.OTHER.value
LANGUAGE_LEVEL_MAX_CHARS = 20

SYSTEM_PROMPT = f"""Kamu mengisi formulir lamaran kerja dari potongan teks CV. Teks dikelompokkan per bagian CV.

Aturan:
1. Salin nilai persis seperti tertulis di teks. Jangan menerjemahkan, merangkum nama, atau menebak.
2. Bila suatu nilai tidak ada di teks, isi "" atau null. Jangan mengarang.
3. Pengalaman kerja hanya pekerjaan nyata (karyawan, magang, freelance, kontrak). Organisasi, kepanitiaan, dan proyek kuliah bukan pengalaman kerja.
4. "mulai" dan "selesai" disalin persis dari teks, misalnya "Jan 2020", "03/2021", "2019", atau "Present".
5. "uraian" disalin dari SEMUA teks tanggung jawab dan pencapaian pekerjaan itu (paragraf pengantar dan setiap butir), tanpa nomor butir; gabungkan dengan "; ".
6. "jenjang" pilih salah satu: {", ".join(DEGREE_VALUES)}, atau "" bila tidak jelas. Sarjana/Bachelor = D4/S1, Diploma 3/Ahli Madya = D3, Master/Magister = S2.
7. "jenis_tes" pilih salah satu: {", ".join(LANGUAGE_VALUES)}, atau {OTHER_LANGUAGE} untuk tes kemampuan bahasa lain yang punya hasil (misalnya JLPT, HSK, DELF). Jangan pakai {OTHER_LANGUAGE} untuk TOEFL, IELTS, atau TOEIC. Untuk {OTHER_LANGUAGE}, isi "nama_tes" persis seperti tertulis dan salah satu dari "skor" (angka) atau "level" (huruf atau tingkat seperti "N2", "B2"). Hanya tes kemampuan bahasa yang punya hasil. Pelatihan, kursus tanpa hasil tes, sertifikat teknologi, dan bahasa yang hanya disebut tanpa hasil tes jangan dimasukkan.
8. Bila pekerjaan disebut di ringkasan dan detail, utamakan tanggal dengan bulan pada detail pekerjaan yang sama. Jangan memasangkan tanggal pekerjaan lain atau menjumlahkan pekerjaan yang tumpang tindih. Bila pasangan tanggal tidak jelas, isi null; jangan mengarang bulan dari tahun saja.
9. "keahlian" berisi kemampuan, teknologi, atau alat. Label peran saja (Lecturer, Developer, Researcher, Quality Engineer) bukan keahlian. Pertahankan kemampuan seperti komunikasi dan kepemimpinan bila tertulis.
10. "perusahaan" hanya nama organisasi pemberi kerja, "jabatan" hanya nama posisi. Jangan menggabungkan keduanya di satu kolom. Contoh: "Software Engineer at PT Maju Jaya" -> perusahaan "PT Maju Jaya", jabatan "Software Engineer"; "PT Maju Jaya | Bandung - Staff Admin" -> perusahaan "PT Maju Jaya", jabatan "Staff Admin". Kota atau lokasi bukan bagian nama perusahaan. Bila tertulis perusahaan tempat bekerja beserta perusahaan penyalur atau outsourcing, salin keduanya persis seperti tertulis, misalnya "PT Bank Contoh (OS PT Penyalur Jaya)".
11. Setiap butir "keahlian" adalah satu nama kemampuan singkat (paling banyak 4 kata), bukan kalimat. Jangan menyalin kalimat tugas atau pencapaian dari uraian pekerjaan ke "keahlian"; dari uraian hanya boleh nama alat atau teknologi yang disebut. Daftar dalam kurung dipecah: "PHP (Laravel, CodeIgniter)" -> "PHP", "Laravel", "CodeIgniter". Keterangan tingkat atau kegunaan dalam kurung ("(Mahir)", "(untuk laporan)") dibuang. Hasil tes bakat atau kepribadian (Peta Bakat, Talents Mapping, StrengthsFinder, DISC, MBTI, misalnya "Analysing", "Cooperating") bukan keahlian.

Balas hanya JSON tanpa teks lain:
{{"pendidikan": [{{"kampus": "", "jenjang": "", "jurusan": "", "ipk": null, "tahun_lulus": null}}],
 "pengalaman": [{{"perusahaan": "", "jabatan": "", "mulai": "", "selesai": "", "uraian": ""}}],
 "proyek": [{{"nama": "", "peran": "", "teknologi": [""]}}],
 "keahlian": [""],
 "bahasa": [{{"jenis_tes": "", "nama_tes": "", "skor": null, "level": ""}}]}}"""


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


# Pengecekan: nilai harus ada di teks CV

def _norm(text: str) -> str:
    text = unicodedata.normalize("NFKC", text or "").lower()
    # Angka 0 di antara huruf hasil salah baca OCR ("0S" untuk "OS") disamakan dengan huruf o
    text = re.sub(r"(?<=[a-z])0|0(?=[a-z])", "o", text)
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
        # Tahun yang benar saja tidak membuktikan bulan atau pasangan tanggal.
        # Izinkan padanan nama bulan (Jan/Januari), tetapi rentangnya harus ada.
        source = fix_month_typos(self.source)
        source = re.sub(r"(?<=[A-Za-z]),\s*(?=\d{4})", " ", source)
        pair = (_parse_date(start, is_end=False, today=today), _parse_date(end, is_end=True, today=today))
        supported = any(
            months_between(m['start'], m['end'], today) is not None
            and (_parse_date(m['start'], is_end=False, today=today),
             _parse_date(m['end'], is_end=True, today=today)) == pair
            for m in DATE_RANGE_RE.finditer(source)
        )
        # "2024 MEI - JUNI": tahun di depan dan bulan akhir tanpa tahun tidak dikenali pola rentang;
        # diterima bila pasangan tanggal yang disalin model bersebelahan persis di teks CV.
        if not supported and f" {_norm(start)} {_norm(end)} " in self.norm:
            supported = True
        if not supported:
            months = None
        if months is None:
            self._reject(field)
        return months


def _standard_test(name: str, score: Any) -> Optional[str]:
    """Jenis baku bila nama sertifikasi sebenarnya TOEFL, IELTS, atau TOEIC."""
    key = name.casefold()
    if "ielts" in key:
        return "IELTS"
    if "toeic" in key:
        return "TOEIC"
    if "toefl" in key:
        if "ibt" in key:
            return "TOEFL_IBT"
        if "itp" in key:
            return "TOEFL_ITP"
        try:
            value = float(str(score).replace(",", "."))
        except (TypeError, ValueError):
            return "TOEFL_ITP"
        return "TOEFL_IBT" if value <= 120 else "TOEFL_ITP"
    return None


def _other_language(item: Dict[str, Any], g: "Grounding") -> Optional[Dict[str, Any]]:
    """Sertifikasi bahasa selain TOEFL/IELTS/TOEIC: nama dan hasilnya wajib tertulis di CV."""
    name = g.text(item.get("nama_tes"), "nama_bahasa")
    if not name or len(name) > 60:
        g._reject("bahasa")
        return None
    standard = _standard_test(name, item.get("skor"))
    if standard:
        # Model salah memilih OTHER untuk tes baku: arahkan ke jenis bakunya, dengan pengecekan yang sama
        score = g.number(item.get("skor"), low=0.0, high=990.0, field="skor_bahasa")
        return {"test_type": standard, "score": score} if score is not None else None
    level = g.text(item.get("level"), "level_bahasa")
    if len(level) > LANGUAGE_LEVEL_MAX_CHARS:
        g._reject("level_bahasa")
        level = ""
    score = g.number(item.get("skor"), low=0.0, high=990.0, field="skor_bahasa")
    if score is None and not level:
        g._reject("bahasa")
        return None
    entry: Dict[str, Any] = {"test_type": OTHER_LANGUAGE, "test_name": name}
    if score is not None:
        entry["score"] = score
    if level:
        entry["level"] = level
    return entry


# Perapian jawaban model (umpan balik TIG: perusahaan masuk jabatan, kalimat tugas masuk keahlian)

_STARTS_WITH_COMPANY = re.compile(r"(?i)^(?:pt|cv)\.?\s+\S")


def _without_company(title: str, company: str) -> str:
    """Jabatan tanpa nama perusahaan yang ikut tertulis di dalamnya ("Staff Admin di PT Maju")."""
    words = [w for w in re.split(r"\W+", company) if w]
    if not words:
        return title
    pattern = r"[\W_]+".join(re.escape(w) for w in words)
    joint = r"(?:\s*(?:\b(?:at|in|di)\b|[-–—|@,/])\s*)?"
    cleaned = re.sub(rf"(?i){joint}\b{pattern}\b{joint}", " ", title)
    return re.sub(r"\s+", " ", cleaned).strip(" -–—|@,/")


def fix_company_title(company: str, title: str) -> "tuple[str, str]":
    """Memisahkan perusahaan dan jabatan yang tergabung atau tertukar di jawaban model.

    Kedua bagian berasal dari teks yang sudah terbukti ada di CV, jadi tidak ada data baru (G-02).
    """
    company, title = (company or "").strip(), (title or "").strip()
    if company and title:
        if _norm(company) == _norm(title):
            # Nama yang sama di kedua kolom: jabatan tidak diketahui
            return (company, "") if COMPANY_MARKERS.search(company) or not _TITLE_WORDS.search(company) else ("", title)
        if f" {_norm(company)} " in f" {_norm(title)} ":
            rest = _without_company(title, company)
            if rest and _norm(rest) != _norm(title):
                return company, rest
        # Tertukar: jabatan berupa "PT ..." dan perusahaan berupa nama posisi
        if (_STARTS_WITH_COMPANY.match(title) and _TITLE_WORDS.search(company)
                and not COMPANY_MARKERS.search(company)):
            return title, company
        return company, title
    if title:
        new_title, new_company = split_title_company(title)
        # Koma atau tanda hubung saja tidak cukup ("Software Engineer, Backend"): perusahaan harus
        # bertanda (PT, Tbk, Inc, ...) atau dipisah "at/di/@/|" yang jelas menunjuk tempat kerja
        explicit = re.search(r"(?i)\s(?:at|di)\s|@|\|", title)
        if new_company and new_title and strip_company_location(new_company) and (
                COMPANY_MARKERS.search(new_company) or (explicit and _TITLE_WORDS.search(new_title))):
            return new_company, new_title
        if _STARTS_WITH_COMPANY.match(title) and not _TITLE_WORDS.search(title):
            return title, ""
        return "", title
    if company:
        new_title, new_company = split_title_company(company)
        if new_company and new_title and _TITLE_WORDS.search(new_title) and COMPANY_MARKERS.search(new_company):
            return new_company, new_title
        if _TITLE_WORDS.search(company) and not COMPANY_MARKERS.search(company):
            return "", company
    return company, title


# Kata sambung dan kata kerja yang menandai kalimat tugas, bukan nama keahlian
_SENTENCE_WORDS = {
    "yang", "untuk", "dengan", "dalam", "pada", "serta", "agar", "sehingga", "oleh", "terhadap", "kepada",
    "the", "to", "for", "with", "by", "from", "into", "on",
}
_TASK_VERB = re.compile(
    r"(?i)^(?:(?:mem|men|meng|meny|ber)[a-z]{3,}(?:kan|i)|di[a-z]{3,}kan|"
    r"membuat|mengelola|menyusun|membantu|merancang|menganalisis|memantau|membangun|memimpin|mengatur|"
    r"menangani|melakukan|bertanggung|bekerja|berperan|bertugas|responsible|"
    r"(?:develop|manag|creat|handl|assist|conduct|implement|maintain|design|coordinat|prepar|perform|"
    # Bahasa Inggris hanya bentuk lampau: bentuk dasar dan -ing sering berupa nama keahlian
    # ("Design Thinking", "Support Vector Machine", "Building Information Modeling")
    r"support|work|analy[sz]|monitor|ensur|provid|organiz|organis|collaborat)(?:ed|d)|built|led)$"
)


def is_skill_phrase(skill: str, descriptions: Collection[str] = ()) -> bool:
    """Nama keahlian singkat, bukan kalimat tugas yang tersalin dari uraian pekerjaan."""
    value = skill.strip()
    words = value.split()
    if not words or len(words) > 6 or value.endswith(".") or ";" in value:
        return False
    if value.count("(") != value.count(")"):
        return False
    lowered = [w.strip(",:()").casefold() for w in words]
    if len(words) >= 3 and _TASK_VERB.match(lowered[0]):
        return False
    if len(words) >= 4 and any(w in _SENTENCE_WORDS for w in lowered):
        return False
    if len(words) >= 4:
        n = f" {_norm(value)} "
        if any(n in f" {_norm(d)} " for d in descriptions if d):
            return False
    return True


def grounded_sections(
    raw: Dict[str, Any],
    state: JevState,
    today: Optional[date] = None,
    report: Optional[Counter] = None,
    exclude_skills: Collection[str] = (),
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
        company, title = fix_company_title(
            _nice_case(g.text(item.get("perusahaan"), "perusahaan")),
            _nice_case(g.text(item.get("jabatan"), "jabatan")),
        )
        exp = {
            # Lokasi di nama perusahaan ("| Bandung", "- Singapore", "Remote") dibuang
            "company_name": strip_company_location(company),
            "job_title": title,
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
    descriptions = [e["job_scope_description"] for e in experiences]
    for value in raw.get("keahlian") or []:
        if not isinstance(value, str):
            continue
        # "PHP (Laravel, Yii)" dipecah; keterangan tingkat/kegunaan dalam kurung dibuang
        for piece in split_skill_list(value) or [value]:
            skill = g.text(piece, "keahlian")
            if not skill or not is_skill_phrase(skill, descriptions):
                if skill:
                    g._reject("keahlian_kalimat")
                continue
            if is_skill_item(skill, exclude_skills) and len(skill) <= 60 and skill.lower() not in seen:
                seen.add(skill.lower())
                skills.append(skill)
    if "keahlian" in raw:
        out["skills"] = skills[:MAX_SKILLS]

    languages = []
    for item in raw.get("bahasa") or []:
        if not isinstance(item, dict):
            continue
        test = item.get("jenis_tes")
        if test == OTHER_LANGUAGE:
            entry = _other_language(item, g)
            if entry:
                languages.append(entry)
            continue
        if test not in LANGUAGE_VALUES:
            continue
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


# Penggabungan dengan draf pembaca kode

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
    # Bagian yang dijawab model dipakai apa adanya; pembaca kode tidak mencampur isinya.
    # Bagian yang tidak dijawab model tetap dari pembaca kode.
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
    # Bagian yang dikenali dikirim berlabel; sisanya (kepala, profil, organisasi, penghargaan, bagian
    # yang judulnya tidak dikenali) ikut sebagai "teks_cv" agar isi CV tidak hilang karena judul yang
    # tidak dikenali. Bagian kontak tidak pernah dikirim. Semua lewat penyaring yang sama: kontak,
    # nama, alamat, usia, baris data terlarang, dan (khusus teks_cv) tanggal lengkap dibuang.
    targeted = {SECTION_MAP[k]: v for k, v in cv_sections.items() if k in SECTION_MAP}
    rest = "\n".join(v for k, v in cv_sections.items() if k not in SECTION_MAP and k != "contact")
    parts = {**targeted, "teks_cv": rest} if rest.strip() else targeted
    state = build_cv_text_state(parts, remove_terms=name_terms)
    if not state.data:
        logger.info("Ekstraksi CV AI generatif dilewati: tidak ada teks yang boleh dikirim")
        return draft
    # Bukan with_timeout(): itu memakai nilai terkecil, sehingga LLM_TIMEOUT (bawaan 60) ikut membatasi
    client = GenAiClient(replace(settings, timeout=EXTRACT_TIMEOUT_SECONDS), transport, breaker=EXTRACT_BREAKER)
    started = time.monotonic()
    try:
        raw = await client.chat_json(
            SYSTEM_PROMPT, json.dumps(state.data, ensure_ascii=False), temperature=0.0, label="ekstraksi-cv"
        )
    except GenAiError as exc:
        logger.warning("Ekstraksi CV dengan AI generatif gagal (%.1f dtk): %s", time.monotonic() - started, exc)
        return draft
    dropped: Counter = Counter()
    sections = grounded_sections(
        raw, state, today, report=dropped, exclude_skills=social_handles(" ".join(cv_sections.values()))
    )
    # Hanya nama bagian dan jumlah; isi CV tidak dicatat
    logger.info(
        "Ekstraksi CV AI generatif %.1f dtk: dikirim %s, terisi %s, dibuang karena tidak ada di CV %s",
        time.monotonic() - started,
        sorted(state.data),
        {k: len(v) for k, v in sections.items()},
        dict(dropped),
    )
    return merge_into_draft(draft, sections)
