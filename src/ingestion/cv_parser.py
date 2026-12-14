"""
Memecah teks CV menjadi bagian dan mengambil isian formulir dengan aturan tetap.

Masukan bisa berupa Markdown dari Docling (judul bagian `## EXPERIENCE`, baris
dalam satu blok sering digabung jadi satu paragraf) atau teks biasa dari
PyMuPDF/DOCX/tempelan (satu baris per baris). Parser harus menangani keduanya.

Hanya nilai yang benar-benar ditemukan di CV yang diisi. Nilai yang tidak
ditemukan dibiarkan kosong.
"""

from __future__ import annotations

import re
from difflib import get_close_matches
from dataclasses import dataclass, field
from datetime import date
from typing import Collection, Dict, List, Optional, Tuple

# Bagian CV

SECTION_KEYWORDS: Dict[str, Tuple[str, ...]] = {
    "about": ("about me", "about", "profile", "personal profile", "summary", "professional summary",
              "profil", "ringkasan", "tentang saya", "objective"),
    "contact": ("contact", "get in contact", "contact me", "contact me at", "kontak", "contact information",
                "hubungi", "hubungi saya", "hubungi kami"),
    "experience": ("experience", "work experience", "professional experience", "employment history",
                   "work history", "pengalaman", "pengalaman kerja", "riwayat pekerjaan",
                   "pengalaman profesional", "career history"),
    "education": ("education", "education history", "educational background", "academic background",
                  "pendidikan", "riwayat pendidikan", "latar belakang pendidikan"),
    "skills": ("skills", "skill", "technical skills", "areas of expertise", "expertise", "other skills",
               "keahlian", "keterampilan", "kemampuan", "kompetensi", "core competencies", "hard skills",
               "soft skills", "tools", "tech stack", "keahlian teknis"),
    "certificate": ("certificate", "certificates", "certification", "certifications", "sertifikat",
                    "sertifikasi", "licenses", "licenses & certifications", "sertifikasi bahasa"),
    "project": ("project", "projects", "proyek", "portfolio", "portofolio", "personal projects"),
    "organization": ("organization", "organizations", "organisasi", "pengalaman organisasi",
                     "volunteer", "volunteering", "kepanitiaan", "leadership"),
    "award": ("award", "awards", "achievement", "achievements", "prestasi", "penghargaan", "honors"),
    "language": ("language", "languages", "bahasa", "kemampuan bahasa"),
    "preference": ("preferensi", "preference", "preferences"),
}
_KEYWORD_TO_SECTION = {kw: key for key, kws in SECTION_KEYWORDS.items() for kw in kws}


def _normalize_heading(line: str) -> str:
    text = re.sub(r"^#+\s*", "", line.strip())
    text = re.sub(r"[^\w&\s]", " ", text.lower())
    return re.sub(r"\s+", " ", text).strip()


# Akar kata judul bagian, untuk judul yang tidak persis ada di SECTION_KEYWORDS
# (misalnya "WORK EXPERIENCES", "Riwayat Pekerjaan Profesional", "Technical Skills & Tools").
# Urutan penting: "pengalaman organisasi" harus menjadi organisasi, bukan pengalaman kerja.
SECTION_ROOTS: Tuple[Tuple[str, Tuple[str, ...]], ...] = (
    ("organization", ("organisasi", "organization", "organisation", "kepanitiaan", "volunteer", "relawan")),
    ("award", ("award", "achievement", "prestasi", "penghargaan", "honor")),
    ("certificate", ("certif", "sertifik", "license", "lisensi", "pelatihan", "training", "course", "kursus",
                     "seminar", "workshop")),
    ("language", ("language", "bahasa")),
    ("project", ("project", "proyek", "projek", "portfolio", "portofolio")),
    ("experience", ("experience", "pengalaman", "employment", "pekerjaan", "career", "karir", "karier",
                    "internship", "magang", "work history")),
    ("education", ("education", "pendidikan", "academic", "akademik", "qualification")),
    ("skills", ("skill", "keahlian", "keterampilan", "kemampuan", "kompetensi", "expertise", "tools",
                "tech stack", "technology", "teknologi", "framework", "knowledge", "pengetahuan", "kekuatan",
                "strength")),
    ("about", ("about", "profile", "profil", "summary", "ringkasan", "objective", "tentang", "deskripsi")),
    ("contact", ("contact", "kontak", "hubungi", "personal", "data diri", "biodata", "informasi pribadi")),
)


# Batas jumlah keahlian dari CV. CV teknis bisa memuat 40+ keahlian sah (uji 19 CV TIG).
MAX_SKILLS = 50


HEADING_FILLER = {
    "and", "dan", "of", "the", "my", "saya", "di", "in", "other", "lainnya", "lain", "riwayat", "history",
    "professional", "profesional", "work", "kerja", "formal", "informal", "non", "technical", "teknis",
    "hard", "soft", "key", "core", "additional", "tambahan", "relevant", "relevan", "background", "latar",
    "belakang", "personal", "pribadi", "highlights", "utama", "related", "terkait", "list", "daftar",
    "selected", "pilihan", "&", "data", "diri", "informasi", "information", "me", "info", "level", "jenjang",
    "yang", "berkaitan", "lengkap", "selengkapnya", "completion",
}

# Judul yang isinya biasanya keahlian walau kata-katanya tidak menyebut keahlian
_EXTRA_HEADINGS = {"informasi tambahan": "skills", "additional information": "skills"}


def _root_of(word: str, all_roots: List[str]) -> Optional[str]:
    """Akar bagian yang memuat kata ini, dengan toleransi salah ketik ("orgnaisasi")."""
    for root in all_roots:
        if root in word:
            return root
    if len(word) >= 6:
        close = get_close_matches(word, [r for r in all_roots if len(r) >= 6], n=1, cutoff=0.8)
        if close:
            return close[0]
    return None


def section_of_heading(line: str) -> Optional[str]:
    """Nama bagian bila baris adalah judul bagian CV (pendek dan cocok kata kunci)."""
    norm = _normalize_heading(line)
    if not norm or len(norm.split()) > 6:
        return None
    exact = _KEYWORD_TO_SECTION.get(norm) or _EXTRA_HEADINGS.get(norm)
    if exact:
        return exact
    # Pencocokan akar kata hanya untuk baris yang tampak seperti judul: judul Markdown
    # dari Docling, HURUF KAPITAL, atau Setiap Kata Kapital; tanpa angka, koma, atau
    # isi setelah titik dua (misalnya "Programming Languages : Go" bukan judul).
    raw = line.strip()
    is_markdown = raw.startswith("#")
    bare = re.sub(r"^#+\s*", "", raw).rstrip(":").strip()
    if re.search(r"\d", norm) or len(norm) > 50 or ":" in bare:
        return None
    # Koma hanya boleh di judul yang jelas judul (Markdown atau HURUF KAPITAL),
    # misalnya "SEMINAR, TRAINING & CERTIFICATION"; "Go, Python, SQL" bukan judul.
    if "," in bare and not (is_markdown or bare.isupper()):
        return None
    words = [w for w in re.split(r"[\s&/,]+", bare) if w]
    small = {"and", "of", "dan", "&", "di", "in", "the", "&amp;"}
    looks_like_title = bare.isupper() or all(w[:1].isupper() or w.lower() in small for w in words)
    if not (is_markdown or looks_like_title):
        return None
    # Setiap kata harus kata judul (akar bagian atau kata pelengkap). Baris seperti
    # "INTERNSHIP IN TELKOM INDONESIA" memuat nama perusahaan, jadi bukan judul.
    all_roots = [root for _, roots in SECTION_ROOTS for root in roots]
    found_roots: List[str] = []
    for word in norm.split():
        if word in HEADING_FILLER:
            continue
        root = _root_of(word, all_roots)
        if root is None:
            return None
        found_roots.append(root)
    if not found_roots:
        return None
    section_of_root = {root: section for section, roots in SECTION_ROOTS for root in roots}
    sections = [section_of_root[r] for r in found_roots]
    # "Pengalaman Organisasi" adalah organisasi; selain itu, kata bagian pertama yang menentukan
    # ("Skills, Achievements & Other Experience" adalah keahlian)
    if "organization" in sections:
        return "organization"
    return sections[0]


_MD_LINK = re.compile(r"\[([^\]\n]*)\]\((?:https?:|mailto:|tel:)[^)\s]*\)")


def normalize_cv_text(text: str) -> str:
    """Membuang pembungkus tautan Markdown "[teks](url)" dari hasil Docling; teksnya dipertahankan.

    Sebagian PDF (misalnya hasil CamScanner) menaruh tautan di setiap baris, sehingga
    judul bagian dan isi baris tidak terbaca.
    """
    return _MD_LINK.sub(r"\1", text)


def split_sections(text: str) -> Dict[str, str]:
    """Memecah teks menjadi bagian. Teks sebelum judul pertama masuk ke "header"."""
    text = normalize_cv_text(text)
    sections: Dict[str, List[str]] = {"header": []}
    # Posisi baris yang di teks asli berupa judul Markdown tak dikenal ("## Nama Perusahaan")
    unknown_headings: Dict[str, set] = {}
    current = "header"
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("<!--"):
            continue
        heading_line = line.rstrip(":")
        key = section_of_heading(heading_line)
        if key:
            current = key
            sections.setdefault(current, [])
            continue
        bucket = sections.setdefault(current, [])
        if line.startswith("#"):
            unknown_headings.setdefault(current, set()).add(len(bucket))
        bucket.append(re.sub(r"^#+\s*", "", line))
    _move_jobs_out_of_skills(sections, unknown_headings.get("skills", set()))
    return {k: "\n".join(v) for k, v in sections.items() if v}


def _move_jobs_out_of_skills(sections: Dict[str, List[str]], headings: set) -> None:
    """Pekerjaan yang terbaca di bawah judul Keahlian dipindah ke Pengalaman.

    Pada CV dua kolom, Docling kadang menaruh daftar pekerjaan setelah daftar keahlian
    tanpa judul "Experience", sehingga tugas kerja ("Fixes & Bugs") terbaca sebagai keahlian
    dan pengalaman kosong. Awal pekerjaan dikenali dari baris pertama bertanggal kerja
    (bulan dan tahun, misalnya "Juli 2022 - Oktober 2022"); judul perusahaan tepat di atasnya
    ikut dipindah.
    """
    lines = sections.get("skills")
    if not lines:
        return
    month_date = re.compile(rf"\b(?:{_MONTH_RE})\.?,?\s+(?:19|20)\d{{2}}", re.IGNORECASE)
    first = next(
        (i for i, ln in enumerate(lines) if DATE_RANGE_RE.search(ln) and month_date.search(ln)),
        None,
    )
    # Hanya bila di sekitar tanggal itu ada jabatan; pelatihan atau sertifikat bertanggal
    # ("AWS re/start, Orbit Academy") bukan pengalaman kerja
    if first is None or not any(_TITLE_WORDS.search(ln) for ln in lines[max(0, first - 2): first + 1]):
        return
    start = first
    for i in range(first, max(-1, first - 3), -1):
        if i in headings:
            start = i
            break
    sections["skills"] = lines[:start]
    sections.setdefault("experience", []).extend(lines[start:])


# Tanggal dan durasi

MONTHS = {
    "jan": 1, "januari": 1, "january": 1,
    "feb": 2, "februari": 2, "february": 2, "pebruari": 2,
    "mar": 3, "maret": 3, "march": 3,
    "apr": 4, "april": 4,
    "may": 5, "mei": 5,
    "jun": 6, "juni": 6, "june": 6,
    "jul": 7, "juli": 7, "july": 7,
    "aug": 8, "agu": 8, "agt": 8, "agust": 8, "agus": 8, "agustus": 8, "august": 8,
    "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "okt": 10, "oktober": 10, "october": 10,
    "nov": 11, "nop": 11, "november": 11, "nopember": 11,
    "dec": 12, "des": 12, "desember": 12, "december": 12,
}
_MONTH_RE = "|".join(sorted(MONTHS, key=len, reverse=True))
_MONTH_TYPO_RE = re.compile(r"\b([A-Za-z]{4,10})(\.?\s+)((?:19|20)\d{2})\b")


def fix_month_typos(text: str) -> str:
    """Membetulkan salah ketik nama bulan di depan tahun ("Februaty 2015" -> "Februari 2015").

    Hanya dipakai untuk membaca tanggal; teks yang tampil ke kandidat tidak diubah.
    """
    def repl(match: "re.Match[str]") -> str:
        word = match.group(1)
        if word.lower() in MONTHS:
            return match.group(0)
        close = get_close_matches(word.lower(), [m for m in MONTHS if len(m) >= 4], n=1, cutoff=0.8)
        return f"{close[0]}{match.group(2)}{match.group(3)}" if close else match.group(0)

    return _MONTH_TYPO_RE.sub(repl, text)
_DATE = rf"(?:(?:{_MONTH_RE})\.?\s+(?:19|20)\d{{2}}|\d{{1,2}}/(?:19|20)\d{{2}}|(?:19|20)\d{{2}})"
_PRESENT = r"(?:present|now|current|sekarang|saat\s+ini|kini)"
DATE_RANGE_RE = re.compile(
    rf"(?P<start>{_DATE})\s*(?:-|–|—|to|sampai|hingga|s/d|s\.d\.)\s*(?P<end>{_DATE}|{_PRESENT})",
    re.IGNORECASE,
)
EXPLICIT_DURATION_RE = re.compile(
    r"\(?\s*(?:(?P<y>\d{1,2})\s*(?:years?|thn|tahun|yrs?))?[\s,]*(?:(?P<m>\d{1,2})\s*(?:months?|bulan|bln|mos?))?\s*\)?",
    re.IGNORECASE,
)
INLINE_DURATION_RE = re.compile(
    r"(?P<n>\d{1,3})\s*(?P<unit>bulan|bln|months?|tahun|thn|years?)\b", re.IGNORECASE
)


def _parse_date(raw: str, *, is_end: bool, today: date) -> Optional[Tuple[int, int]]:
    raw = fix_month_typos(raw.strip()).lower().rstrip(".")
    raw = re.sub(r"\s*,\s*", " ", raw).strip()  # "April, 2023" dan "September,2021"
    if re.fullmatch(_PRESENT, raw, re.IGNORECASE):
        return today.year, today.month
    match = re.fullmatch(rf"(\d{{4}})\s+({_MONTH_RE})\.?", raw)  # "2024 Mei"
    if match:
        return int(match.group(1)), MONTHS[match.group(2)]
    match = re.fullmatch(rf"({_MONTH_RE})\.?\s+(\d{{4}})", raw)
    if match:
        return int(match.group(2)), MONTHS[match.group(1)]
    match = re.fullmatch(r"(\d{1,2})/(\d{4})", raw)
    if match:
        return int(match.group(2)), max(1, min(12, int(match.group(1))))
    match = re.fullmatch(r"(\d{4})", raw)
    if match:
        return int(match.group(1)), 12 if is_end else 1
    return None


def months_between(start: str, end: str, today: Optional[date] = None) -> Optional[int]:
    # Tahun tanpa bulan tidak membuktikan Januari/Desember. Kandidat melengkapi
    # durasi sendiri bila CV hanya memberikan rentang tahun.
    if re.fullmatch(r"\s*\d{4}\s*", start) or re.fullmatch(r"\s*\d{4}\s*", end):
        return None
    today = today or date.today()
    s = _parse_date(start, is_end=False, today=today)
    e = _parse_date(end, is_end=True, today=today)
    # "2024 MEI - JUNI": bulan akhir tanpa tahun mengikuti tahun mulai (atau tahun berikutnya)
    if s and e is None:
        month_only = re.fullmatch(rf"({_MONTH_RE})\.?", fix_month_typos(end.strip()).lower().strip(" ."))
        if month_only:
            month = MONTHS[month_only.group(1)]
            e = (s[0] + (1 if month < s[1] else 0), month)
    if not s or not e:
        return None
    months = (e[0] - s[0]) * 12 + (e[1] - s[1]) + 1
    return months if 0 < months <= 600 else None


def _explicit_duration(text: str) -> Optional[int]:
    """Durasi yang ditulis kandidat, misalnya "(3 years, 1 months)" atau "(2 month)"."""
    match = re.match(r"\s*\(([^)]*)\)", text)
    if not match:
        return None
    inner = match.group(1)
    years = re.search(r"(\d{1,2})\s*(?:years?|tahun|thn|yrs?)", inner, re.IGNORECASE)
    months = re.search(r"(\d{1,2})\s*(?:months?|bulan|bln|mos?)", inner, re.IGNORECASE)
    if not years and not months:
        return None
    return (int(years.group(1)) * 12 if years else 0) + (int(months.group(1)) if months else 0)


# Pengalaman kerja

COMPANY_MARKERS = re.compile(
    r"\b(?:pt|cv|tbk|inc|ltd|llc|corp|corporation|company|co|group|bank|persero|perum|"
    r"koperasi|yayasan|universitas|university|dinas|kementerian|badan|startup|studio|agency|"
    r"telkom|consulting|solutions?|technologies|teknologi|indonesia)\b\.?",
    re.IGNORECASE,
)
_UPPER_TOKEN = r"[A-Z0-9(][A-Z0-9.&,()'/+-]*"
# Rangkaian kata berhuruf kapital di akhir teks, dimulai di awal kata
_UPPER_SUFFIX_RE = re.compile(rf"(?<!\S)((?:{_UPPER_TOKEN}\s+)*{_UPPER_TOKEN})\s*$")
_ABBREVIATIONS = {"PT.", "(PT.", "CV.", "(CV.", "TBK.", "CO.", "INC.", "LTD.", "ST.", "DR.", "IR.", "S.KOM."}
_BULLET_RE = re.compile(r"^\s*(?:[-*+•·«»▪◦●○➢>]|\d+[.)])\s*")


@dataclass
class ExperienceEntry:
    job_title: str
    company_name: str
    duration_months: Optional[int]
    job_scope_description: str
    period: str = ""


def _strip_bullets(line: str) -> str:
    previous = None
    while previous != line:
        previous, line = line, _BULLET_RE.sub("", line)
    return line.strip()


def _clean(text: str) -> str:
    lines = [_strip_bullets(ln) for ln in text.splitlines()]
    text = " ".join(ln for ln in lines if ln)
    return re.sub(r"\s+", " ", text).strip(" ,;|-–—")


def _nice_case(text: str) -> str:
    """Huruf kapital semua menjadi Title Case, kecuali singkatan seperti PT, CV, IT."""
    if not text or text != text.upper():
        return text
    keep_upper = {"PT", "PT.", "CV", "CV.", "IT", "UI", "UX", "HR", "QA", "BNSP", "TBK", "TBK.", "OS", "SMK",
                  "SMKN", "SMA", "SMAN", "UMKM", "IBM", "AI", "API", "ITB", "UGM"}
    small = {"of", "in", "and", "dan", "di", "the", "at", "for", "untuk"}
    words = []
    for i, word in enumerate(text.split()):
        bare = word.strip("().,")
        if i > 0 and bare.lower() in small:
            words.append(word.lower())
        elif bare.upper() in keep_upper or len(bare) <= 2 and bare.isalpha() or (
            bare.isalpha() and len(bare) <= 3 and len(re.findall(r"[AEIOU]", bare.upper())) <= 1
        ):  # singkatan pendek, misalnya OJK, BCA, BRI
            words.append(word)
        else:
            words.append(word.capitalize() if word[:1] != "(" else "(" + word[1:].capitalize())
    return " ".join(words)


def split_title_company(header: str) -> Tuple[str, str]:
    header = _clean(header)
    header = INLINE_DURATION_RE.sub("", header)
    header = re.sub(r"\(\s*[,;]?\s*\)", "", header)
    header = re.sub(r"[,;\s]+\)", ")", header).strip(" ,;")
    for sep in (r"\s+(?:in|at|di)\s+", r"\s+[-–—|@l]\s+", r"\s*,\s*"):
        parts = re.split(sep, header, maxsplit=1, flags=re.IGNORECASE)
        if len(parts) == 2 and all(p.strip() for p in parts):
            left, right = parts[0].strip(), parts[1].strip()
            if COMPANY_MARKERS.search(left) and not COMPANY_MARKERS.search(right):
                return _nice_case(_drop_leading_place(right)), _nice_case(left)
            return _nice_case(left), _nice_case(right)
    match = re.match(r"^(?P<out>[^()]+?)\s*\((?P<in>.+)\)\s*$", header)
    if match:
        outside, inside = match.group("out").strip(), match.group("in").strip(" ,")
        if COMPANY_MARKERS.search(outside) and not COMPANY_MARKERS.search(inside):
            return _nice_case(inside), _nice_case(outside)
        return _nice_case(outside), _nice_case(inside)
    # "Quality Assurance Engineer PT Contoh Sentosa": perusahaan dimulai dari PT/CV
    match = re.match(r"^(?P<title>\S.*?)\s+(?P<company>(?:PT|CV)\.?\s+\S.*)$", header)
    if match:
        return _nice_case(match.group("title")), _nice_case(match.group("company"))
    # "Full Stack Developer Satustop Finansial Solusi": jabatan berakhir di kata jabatan terakhir,
    # sisanya (berhuruf kapital) nama perusahaan
    match = _TITLE_THEN_NAME_RE.match(header)
    if (match and not _TITLE_WORDS.search(match.group("company"))
            and match.group("company").casefold() not in _CITY_SET):
        return _nice_case(match.group("title")), _nice_case(match.group("company"))
    return _nice_case(header), ""


def _drop_leading_place(title: str) -> str:
    """ "Bandung Software Engineer" (kota perusahaan yang tergabung ke jabatan) menjadi "Software Engineer"."""
    words = title.split()
    for n in (3, 2, 1):
        if len(words) > n and " ".join(words[:n]).strip(",").casefold() in _PLACE_WORDS:
            rest = " ".join(words[n:]).lstrip(", |-–—")
            return rest if _TITLE_WORDS.search(rest) else title
    return title


def _upper_suffix(text: str) -> Optional[int]:
    """Posisi awal judul berhuruf kapital di akhir teks, atau None."""
    match = _UPPER_SUFFIX_RE.search(text)
    if not match or sum(ch.isalpha() for ch in match.group(1)) < 4:
        return None
    start = match.start(1)
    # "klien UMKM. KETUA HIMPUNAN" -> judul dimulai setelah akhir kalimat "UMKM."
    tokens = list(re.finditer(r"\S+", match.group(1)))
    for tok in reversed(tokens[:-1]):
        if tok.group().endswith(".") and tok.group().upper() not in _ABBREVIATIONS:
            return start + tok.end()
    return start


_TITLE_WORDS = re.compile(
    r"\b(?:developer|engineer|analyst|manager|designer|intern|internship|staff|programmer|lead|leader|consultant|"
    r"specialist|officer|administrator|support|tester|qa|quality|scientist|architect|freelance|freelancer|magang|"
    r"guru|teacher|trainer|tutor|lecturer|dosen|head|director|coordinator|koordinator|supervisor|assistant|asisten)\b",
    re.IGNORECASE,
)
_COMPANY_CITY_SPLIT = re.compile(r"\s+(?:l|\||-|–|—)\s+|\s*\|\s*")
_TITLE_THEN_NAME_RE = re.compile(
    r"^(?P<title>(?:\S+\s+){0,4}?(?i:" + _TITLE_WORDS.pattern + r"))\s+"
    r"(?P<company>[A-Z][\w&.'-]*(?:\s+(?:[A-Z0-9][\w&.'()-]*|&|of|dan|and)){0,6})$"
)


def _is_title_line(line: str) -> bool:
    line = line.strip()
    return (bool(line) and not _BULLET_RE.match(line) and not line.endswith(".") and len(line.split()) <= 8
            and bool(_TITLE_WORDS.search(line)) and not COMPANY_MARKERS.search(line))


def _is_name_line(line: str) -> bool:
    """Baris pendek berupa nama (perusahaan) di atas jabatan: bukan butir, bukan kalimat, bukan jabatan.

    Contoh: "PT MILLENNIA SOLUSI", "Phire Studio". Setiap kata diawali huruf kapital atau angka.
    """
    raw = line.strip()
    if not raw or _BULLET_RE.match(raw) or raw.endswith((".", ":")) or DATE_RANGE_RE.search(raw):
        return False
    # "Technologies: Javascript, HTML" adalah daftar, bukan nama
    if ":" in raw or ("," in raw and not COMPANY_MARKERS.search(raw)):
        return False
    name = _COMPANY_CITY_SPLIT.split(raw)[0].strip()
    words = name.split()
    if not 1 <= len(words) <= 6 or _TITLE_WORDS.search(name) and not COMPANY_MARKERS.search(name):
        return False
    return bool(COMPANY_MARKERS.search(name)) or all(w[:1].isupper() or w[:1].isdigit() or w in ("&", "of", "dan") for w in words)


def _is_company_line(line: str) -> bool:
    line = line.strip()
    return (bool(line) and not _BULLET_RE.match(line) and len(line.split()) <= 12
            and (bool(COMPANY_MARKERS.search(line)) or bool(re.search(r"\s(?:l|\|)\s", line))))


def _title_from_segment(segment: str) -> Tuple[str, str]:
    """Memisahkan (sisa uraian sebelumnya, judul entri berikutnya) dari teks sebelum rentang tanggal."""
    # Baris yang hanya berisi tanda butir ("- " sebelum tanggal) bukan judul
    lines = [ln for ln in segment.split("\n") if _strip_bullets(ln).strip(" -–—|")]
    if not lines:
        return "", ""
    # Judul yang membungkus ke baris berikutnya: "(PT. CONTOH" lalu "NAMA PERUSAHAAN)"
    if len(lines) >= 2 and lines[-1].count(")") > lines[-1].count("(") and lines[-2].count("(") > lines[-2].count(")"):
        lines = lines[:-2] + [lines[-2].strip() + " " + lines[-1].strip()]
    before_lines, last = lines[:-1], lines[-1].strip()
    # "Backend Developer" lalu "PT Contoh l Bandung": dua baris membentuk satu judul entri
    if before_lines and _is_company_line(last) and _is_title_line(before_lines[-1]):
        title = before_lines.pop().strip()
        company = _COMPANY_CITY_SPLIT.split(last)[0].strip()
        return "\n".join(before_lines), f"{title} at {company}"
    # Kebalikannya: "PT Talenta Contoh" (atau "Phire Studio") lalu "Fullstack Developer"
    if before_lines and _is_title_line(last) and _is_name_line(before_lines[-1]):
        company = _COMPANY_CITY_SPLIT.split(_strip_bullets(before_lines.pop()))[0].strip()
        return "\n".join(before_lines), f"{_strip_bullets(last)} at {company}"
    cut = _upper_suffix(last)
    if cut is not None and cut > 0:
        before_lines.append(last[:cut])
        return "\n".join(before_lines), last[cut:].strip()
    if cut == 0 or len(lines) > 1:
        return "\n".join(before_lines), last
    before, sep, tail = last.rpartition(". ")
    # "Software Developer PT. Contoh": titik singkatan PT/CV bukan akhir kalimat
    if sep and len(tail.split()) <= 12 and (before.split()[-1:] or [""])[0].upper() + "." not in _ABBREVIATIONS | {"SR.", "JR."}:
        return before + ".", tail
    return "", last


def parse_experiences(section_text: str, today: Optional[date] = None) -> List[ExperienceEntry]:
    text = fix_month_typos(section_text.strip())
    # "April, 2023" ditulis dengan koma; samakan dengan "April 2023"
    text = re.sub(rf"\b({_MONTH_RE})\.?,\s*((?:19|20)\d{{2}})\b", r"\1 \2", text, flags=re.IGNORECASE)
    if not text:
        return []
    ranges = list(DATE_RANGE_RE.finditer(text))
    if ranges:
        if _is_date_first(text, ranges):
            entries = _parse_date_first_experiences(text, ranges, today)
        else:
            entries = _parse_dated_experiences(text, ranges, today)
    else:
        entries = _parse_duration_line_experiences(text)
    # Tata letak "Jabatan / Perusahaan / butir tugas" dengan tanggal di kolom lain: pembacaan
    # berpatokan tanggal memasangkan kalimat uraian sebagai jabatan. Pakai pasangan jabatan-perusahaan
    # bila hasilnya lebih banyak entri yang tampak benar.
    paired = _parse_title_company_pairs(text, today)
    if sum(_looks_like_job(e) for e in paired) > sum(_looks_like_job(e) for e in entries):
        return paired
    return entries


def _looks_like_job(entry: ExperienceEntry) -> bool:
    """Jabatan pendek yang memuat kata jabatan, bukan kalimat uraian."""
    title = entry.job_title.strip()
    return (bool(title) and len(title.split()) <= 8 and not title.endswith(".")
            and bool(_TITLE_WORDS.search(title)))


def _parse_title_company_pairs(text: str, today: Optional[date]) -> List[ExperienceEntry]:
    """Entri dari pasangan baris jabatan lalu perusahaan, misalnya "Lead Backend Developer" lalu
    "PT. Contoh Teknologi". Satu baris tanggal boleh berada di antara keduanya atau tepat di bawahnya.

    Durasi hanya diisi bila blok entri memuat tepat satu rentang tanggal; tanggal yang terkumpul di
    kolom lain tidak dipasangkan dengan tebakan (G-02).
    """
    lines = [ln.strip() for ln in text.split("\n")]
    starts: List[Tuple[int, int]] = []  # (baris jabatan, baris perusahaan)
    for i, line in enumerate(lines):
        if not _is_title_line(line) or DATE_RANGE_RE.search(line):
            continue
        j = i + 1
        if j < len(lines) and DATE_RANGE_RE.fullmatch(_strip_bullets(lines[j]).strip(" ()|-–—")):
            j += 1
        if j < len(lines) and _is_company_line(lines[j]) and not _is_title_line(lines[j]):
            starts.append((i, j))
    entries: List[ExperienceEntry] = []
    for k, (ti, ci) in enumerate(starts):
        end = starts[k + 1][0] if k + 1 < len(starts) else len(lines)
        block = "\n".join(lines[ti:end])
        ranges = list(DATE_RANGE_RE.finditer(block))
        duration = None
        if len(ranges) == 1:
            explicit = _explicit_duration(block[ranges[0].end():])
            duration = explicit if explicit is not None else months_between(
                ranges[0].group("start"), ranges[0].group("end"), today
            )
        desc_lines = [ln for ln in lines[ci + 1:end] if not DATE_RANGE_RE.fullmatch(_strip_bullets(ln).strip(" ()|-–—"))]
        company = _COMPANY_CITY_SPLIT.split(_strip_bullets(lines[ci]))[0].strip()
        company = re.sub(r",\s*[^,]+$", lambda m: "" if m.group(0)[1:].strip().casefold() in _CITY_SET else m.group(0), company)
        entries.append(
            ExperienceEntry(
                job_title=_nice_case(_strip_bullets(lines[ti])),
                company_name=_nice_case(company),
                duration_months=duration,
                job_scope_description=_clean("\n".join(desc_lines)),
                period=ranges[0].group(0) if len(ranges) == 1 else "",
            )
        )
    return entries


def _is_date_first(text: str, ranges: list) -> bool:
    """Tata letak "APRIL 2015 – MAY 2015" lalu "SURVEYOR, PT CONTOH" di baris berikutnya.

    Ciri: tidak ada teks sebelum rentang tanggal pertama, dan rentang tanggal berdiri
    sendiri di barisnya.
    """
    if _strip_bullets(text[: ranges[0].start()]).strip():
        return False
    for match in ranges:
        line_start = text.rfind("\n", 0, match.start()) + 1
        line_end = text.find("\n", match.end())
        line = text[line_start: line_end if line_end >= 0 else len(text)]
        rest = _strip_bullets(line.replace(match.group(0), "")).strip(" -–—|()")
        if rest and not EXPLICIT_DURATION_RE.fullmatch(rest):
            return False
    return True


def _parse_date_first_experiences(text: str, ranges: list, today: Optional[date]) -> List[ExperienceEntry]:
    entries: List[ExperienceEntry] = []
    for i, match in enumerate(ranges):
        block_end = ranges[i + 1].start() if i + 1 < len(ranges) else len(text)
        after = text[match.end(): block_end]
        explicit = _explicit_duration(after)
        duration = explicit if explicit is not None else months_between(match.group("start"), match.group("end"), today)
        lines = [ln.strip() for ln in after.splitlines()]
        lines = [ln for ln in lines if ln and not EXPLICIT_DURATION_RE.fullmatch(ln.strip(" ()"))]
        if not lines:
            continue
        title, company = split_title_company(_strip_bullets(lines[0]))
        entries.append(
            ExperienceEntry(
                job_title=title,
                company_name=company,
                duration_months=duration,
                job_scope_description=_clean("\n".join(lines[1:])),
                period=match.group(0),
            )
        )
    return [e for e in entries if e.job_title]


def _parse_dated_experiences(text: str, ranges: list, today: Optional[date]) -> List[ExperienceEntry]:
    entries: List[ExperienceEntry] = []
    cursor = 0
    pending_header = ""
    for i, match in enumerate(ranges):
        segment = text[cursor: match.start()]
        if i == 0:
            prev_desc, header = _title_from_segment(segment)
        else:
            prev_desc, header = _title_from_segment(segment)
            entries[-1].job_scope_description = _clean(prev_desc)
        pending_header = header
        after = text[match.end():]
        explicit = _explicit_duration(after)
        duration = explicit if explicit is not None else months_between(match.group("start"), match.group("end"), today)
        cursor = match.end()
        dur_match = re.match(r"\s*\([^)]*\)", after)
        if explicit is not None and dur_match:
            cursor += dur_match.end()
        title, company = split_title_company(pending_header.rstrip(" (-–—|,"))
        date_line_start = text.rfind("\n", 0, match.start()) + 1
        date_inline = text[date_line_start:match.start()].strip(" (-–—|,") != ""
        # "ProSpark Pte Ltd - Singapore  Jul 2024 - Aug 2024" lalu "Full Stack Developer" di baris
        # berikutnya: judul sebelum tanggal adalah perusahaan, jabatan ada di bawah tanggal
        below = re.match(r"[ \t)]*\n([^\n]+)", text[cursor:])
        header_clean = _strip_bullets(pending_header).strip(" (-–—|,")
        if (below and header_clean and not _TITLE_WORDS.search(header_clean)
                and _is_title_line(below.group(1)) and not _is_company_line(below.group(1))):
            title = _nice_case(_strip_bullets(below.group(1)))
            company = _nice_case(_COMPANY_CITY_SPLIT.split(header_clean)[0].strip())
            cursor += below.end()
        elif not company and date_inline:
            # "Senior Web Developer (Sep 2021 - Current)" lalu "PT Contoh - Bandung" di baris berikutnya
            nxt = re.match(r"[\s)]*\n([^\n]+)", text[cursor:])
            if nxt and _is_company_line(nxt.group(1)):
                company = _nice_case(_COMPANY_CITY_SPLIT.split(nxt.group(1).strip())[0].strip())
                cursor += nxt.end()
        entries.append(
            ExperienceEntry(
                job_title=title.rstrip(" (-–—|,"),
                company_name=company,
                duration_months=duration,
                job_scope_description="",
                period=match.group(0),
            )
        )
    if entries:
        entries[-1].job_scope_description = _clean(text[cursor:])
    return [e for e in entries if e.job_title]


def _parse_duration_line_experiences(text: str) -> List[ExperienceEntry]:
    """Format "PT Contoh (Backend Engineer, 30 bulan)" diikuti uraian di baris berikutnya."""
    entries: List[ExperienceEntry] = []
    for line in text.splitlines():
        line = _BULLET_RE.sub("", line).strip()
        if not line:
            continue
        duration = INLINE_DURATION_RE.search(line)
        if duration and len(line) <= 160:
            n = int(duration.group("n"))
            months = n * 12 if duration.group("unit").lower().startswith(("t", "y")) else n
            title, company = split_title_company(line)
            entries.append(ExperienceEntry(title, company, months, ""))
        elif entries:
            desc = entries[-1].job_scope_description
            entries[-1].job_scope_description = (desc + " " + line).strip()
    return [e for e in entries if e.job_title]


# Pendidikan

INSTITUTION_RE = re.compile(
    r"(?P<name>\b(?:universitas|university|institut|institute|politeknik|polytechnic|state\s+polytechnic|"
    r"sekolah\s+tinggi|akademi|academy|college|stmik|stie|uin|iain|smkn?|sman?|madrasah|"
    r"vocational\s+high\s+school|senior\s+high\s+school|high\s+school)\b[^,\n|]*)",
    re.IGNORECASE,
)
GENERIC_SCHOOL = {"vocational high school", "senior high school", "high school"}
GPA_RE = re.compile(r"(?:ipk|gpa)\s*[:=]?\s*([0-4](?:[.,]\d{1,2})?)(?:\s*/\s*4(?:[.,]0{1,2})?)?", re.IGNORECASE)
YEAR_RE = re.compile(r"\b((?:19|20)\d{2})\b")
MAJOR_RE = re.compile(
    r"(?:major(?:ing)?\s+in|jurusan|program\s+studi|prodi|department\s+of|fakultas)\s*:?\s*"
    r"(?P<major>[A-Za-z][A-Za-z &]+?)(?=\s*(?:,|\||\(|\d|$|\n|ipk|gpa|-))",
    re.IGNORECASE,
)
DEGREE_PREFIX_MAJOR_RE = re.compile(
    r"\b(?i:s1|s2|s3|d3|d4|sarjana|magister|bachelor\s+of\s+[a-z ]+?|master\s+of\s+[a-z ]+?)\s*[-:]?\s*"
    r"(?P<major>(?:[A-Z][a-z]+)(?:\s+(?:[A-Z][a-z]+|&|dan))*)",
)


_DEGREE_LINE_RE = re.compile(r"\b(?:degree|majoring|major\s+in|jurusan|program\s+studi|prodi|gelar)\b", re.IGNORECASE)


def degree_level_from_text(text: str) -> str:
    low = text.lower()
    if re.search(r"\b(?:s3|doktor|doctor(?:al)?|ph\.?\s?d)\b", low):
        return "S3"
    if re.search(r"\b(?:s2|magister|master|m\.\s?(?:sc|kom|t|m))\b", low):
        return "S2"
    if re.search(r"\b(?:s1|d4|d-iv|div|sarjana|bachelor|applied\s+science|s\.\s?(?:kom|t|si|e|tr\.?\s?kom))\b", low):
        return "D4/S1"
    if re.search(r"\b(?:d3|d-iii|diii|diploma|ahli\s+madya|a\.\s?md|associate'?s?(?:\s+degree)?)\b", low):
        return "D3"
    if re.search(r"\b(?:sma|smk|smkn|sman|ma|madrasah\s+aliyah|high\s+school|vocational)\b", low):
        return "SMA/SMK"
    return ""


@dataclass
class EducationEntry:
    institution_name: str
    degree_level: str
    major: str
    gpa: Optional[float]
    graduation_year: Optional[int]
    source_text: str = field(default="", repr=False)


def _institution_name(raw: str) -> str:
    name = re.sub(r"\s*\([^)]*\)\s*", " ", raw)  # "(ITB)" dihapus
    name = re.split(r"\s+(?:-|–|\|)\s+|,|\s+(?:ipk|gpa)\b", name, flags=re.IGNORECASE)[0]
    name = YEAR_RE.sub("", name)
    return _nice_case(re.sub(r"\s+", " ", name).strip(" .-"))


def _major(chunk: str) -> str:
    # Jurusan yang membungkus baris: "MAJOR IN COMPUTER AND" lalu "NETWORK ENGINEERING"
    chunk = re.sub(r"(?i)\b(and|dan|of|&)[ \t]*\n[ \t]*", r"\1 ", chunk)
    match = MAJOR_RE.search(chunk)
    if match:
        return _nice_case(match.group("major").strip())
    match = DEGREE_PREFIX_MAJOR_RE.search(chunk)
    if match:
        return match.group("major").strip()
    return ""


def _gpa(chunk: str) -> Optional[float]:
    match = GPA_RE.search(chunk)
    if not match:
        return None
    value = float(match.group(1).replace(",", "."))
    return value if 0.0 <= value <= 4.0 else None


def parse_education(section_text: str) -> List[EducationEntry]:
    text = section_text.strip()
    matches = [m for m in INSTITUTION_RE.finditer(text)]
    if not matches:
        return []
    starts = []
    for i, match in enumerate(matches):
        start = text.rfind("\n", 0, match.start()) + 1 if i == 0 else match.start()
        # Baris gelar yang ditulis di atas nama kampus ("Bachelor Degree of Information System"
        # lalu "HASANUDDIN UNIVERSITY") ikut entri kampus itu. Baris bertahun tidak diambil karena
        # biasanya milik entri sebelumnya ("Bachelor ..., 2020" di bawah kampus pertama).
        line_start = text.rfind("\n", 0, match.start()) + 1
        prefix = text[line_start:match.start()]
        # Awalan pendek tanpa angka di baris yang sama adalah bagian nama kampus ("HASANUDDIN UNIVERSITY")
        if not re.search(r"\d", prefix) and len(prefix.split()) <= 6:
            start = line_start
            for _ in range(2):
                prev_start = text.rfind("\n", 0, max(start - 1, 0)) + 1
                prev = text[prev_start:start].strip()
                if (start == 0 or not prev or YEAR_RE.search(prev) or INSTITUTION_RE.search(prev)
                        or not (degree_level_from_text(prev) or _DEGREE_LINE_RE.search(prev))):
                    break
                start = prev_start
        if starts:
            start = max(start, starts[-1] + 1)
        starts.append(start)
    chunks: List[Tuple[str, str]] = []  # (nama institusi, potongan teks)
    for i, match in enumerate(matches):
        end = starts[i + 1] if i + 1 < len(matches) else len(text)
        chunks.append((match.group("name"), text[starts[i]:end]))

    # Gabungkan potongan tanpa tahun/IPK dengan potongan berikutnya, misalnya
    # "VOCATIONAL HIGH SCHOOL, MAJOR IN ..." + "SMKN 1 Dlanggu, 2016".
    merged: List[Tuple[str, str]] = []
    carry: Optional[Tuple[str, str]] = None
    for name, chunk in chunks:
        if carry:
            first_name = carry[0]
            chosen = name if first_name.strip().lower() in GENERIC_SCHOOL else first_name
            name, chunk = chosen, carry[1] + " " + chunk
            carry = None
        if not YEAR_RE.search(chunk) and not GPA_RE.search(chunk):
            carry = (name, chunk)
            continue
        merged.append((name, chunk))
    if carry:
        merged.append(carry)

    # Teks sebelum institusi pertama di baris yang sama (misalnya "S1 Teknik
    # Informatika - Universitas Indonesia") ikut menjadi bagian entri pertama.
    entries: List[EducationEntry] = []
    for name, chunk in merged:
        years = YEAR_RE.findall(chunk)
        entries.append(
            EducationEntry(
                institution_name=_institution_name(name),
                degree_level=degree_level_from_text(chunk),
                major=_major(chunk),
                gpa=_gpa(chunk),
                graduation_year=int(years[-1]) if years else None,
                source_text=_clean(chunk),
            )
        )
    return entries


# Keahlian

SKILL_LABELS = re.compile(
    r"(?:programming\s+langu\w*|bahasa\s+pemrograman|frameworks?(?:\s+(?:and|&)\s+libraries)?|libraries|"
    r"database(?:\s+systems?)?|basis\s+data|version\s+control|other\s+tools|tools|devops|cloud|"
    r"operating\s+systems?|testing|soft\s+skills?|hard\s+skills?|technical\s+skills?|design)\s*:",
    re.IGNORECASE,
)


_SKILL_ADDRESS_RE = re.compile(
    r"^(?:address|alamat)\b|\b(?:jl|jln|jalan|gg|gang)\.?\s|\brt\.?\s*\d|\brw\.?\s*\d"
    r"|\b(?:kec|kecamatan|kel|kelurahan|kab|kabupaten)\.?\s|\bkode\s+pos\b",
    re.IGNORECASE,
)
_DANGLING_WORDS = {"and", "or", "dan", "atau", "of", "for", "with", "to", "in", "the", "a", "an", "yang", "untuk", "dengan"}

# Label peran yang sering ikut terbaca dari kolom Expertise, bukan kemampuan.
_ROLE_ONLY = {"lecturer", "developer", "researcher", "quality engineer", "dosen", "peneliti"}


CITY_NAMES = (
    "Jakarta Pusat", "Jakarta Utara", "Jakarta Selatan", "Jakarta Barat", "Jakarta Timur", "Jakarta",
    "Tangerang Selatan", "Tangerang", "Bandar Lampung", "Banda Aceh", "Tanjung Pinang", "Pangkal Pinang",
    "Bandung Barat", "Bandung", "Bekasi", "Bogor", "Depok", "Cimahi", "Cirebon", "Sukabumi", "Garut",
    "Tasikmalaya", "Karawang", "Purwakarta", "Subang", "Sumedang", "Cianjur", "Indramayu", "Kuningan",
    "Majalengka", "Serang", "Cilegon", "Semarang", "Yogyakarta", "Sleman", "Bantul", "Surakarta", "Solo",
    "Magelang", "Salatiga", "Pekalongan", "Tegal", "Purwokerto", "Cilacap", "Kudus", "Klaten", "Surabaya",
    "Malang", "Sidoarjo", "Gresik", "Kediri", "Jember", "Banyuwangi", "Mojokerto", "Madiun", "Denpasar",
    "Badung", "Medan", "Palembang", "Batam", "Pekanbaru", "Padang", "Jambi", "Bengkulu", "Pontianak",
    "Banjarmasin", "Balikpapan", "Samarinda", "Makassar", "Manado", "Kendari", "Palu", "Ambon", "Jayapura",
    "Mataram", "Kupang", "Lhokseumawe", "Cikarang", "Cileungsi", "Cibinong", "Bintaro", "Ciputat",
)
_CITY_SET = {name.casefold() for name in CITY_NAMES}
_PLACE_WORDS = _CITY_SET | {
    "indonesia", "singapore", "singapura", "malaysia", "australia", "japan", "jepang", "remote", "wfh",
    "work from home", "hybrid", "onsite", "on-site", "on site", "jawa barat", "jawa tengah", "jawa timur",
    "west java", "central java", "east java", "dki jakarta", "di yogyakarta", "daerah istimewa yogyakarta",
    "banten", "bali", "id", "yk", "jabodetabek",
}


def strip_company_location(name: str) -> str:
    """Membuang lokasi yang menempel di nama perusahaan.

    "ProSpark Pte Ltd - Singapore" menjadi "ProSpark Pte Ltd", "PT Contoh | Bandung" menjadi
    "PT Contoh", "PT Contoh, Jakarta, Indonesia" menjadi "PT Contoh". Nama yang hanya berisi
    lokasi ("Remote", "Bandung") dikosongkan: itu bukan nama perusahaan (G-02).
    """
    name = (name or "").strip()

    def is_place(text: str) -> bool:
        parts = [p.strip(" .()").casefold() for p in text.split(",")]
        return bool(parts) and all(p in _PLACE_WORDS for p in parts if p) and any(parts)

    if is_place(name):
        return ""
    while True:
        m = re.search(r"(?:\s+(?:l|\||-|–|—)\s+|\s*\|\s*|\s*,\s*)([^|,–—]+(?:,[^|,–—]+)*)$", name)
        if not m or not is_place(m.group(1)) or not name[:m.start()].strip():
            return name
        name = name[:m.start()].strip()
_STRAY_WORDS = {"in", "at", "on", "of", "and", "the", "di", "dan", "ke", "yang"}

# Nama platform atau alamat situs yang ikut terbaca dari kolom kontak bukan kemampuan
_PLATFORM_ONLY = {
    "linkedin", "github", "gitlab", "instagram", "twitter", "facebook", "tiktok", "telegram",
    "whatsapp", "behance", "dribbble", "portfolio", "website",
}
_SITE_ADDRESS_RE = re.compile(r"\b[\w-]+\.(?:com|co\.id|web\.id|ac\.id|id)\b", re.IGNORECASE)
_HANDLE_URL_RE = re.compile(
    r"(?:linkedin\.com/(?:in|pub)|github\.com|gitlab\.com|instagram\.com|twitter\.com|x\.com|"
    r"tiktok\.com/@?|t\.me|behance\.net)/@?([A-Za-z0-9_.-]{3,40})",
    re.IGNORECASE,
)
_HANDLE_LABEL_RE = re.compile(
    r"\b(?:linkedin|github|gitlab|instagram|ig|twitter|telegram|tiktok)\s*[:\-]\s*@?([A-Za-z0-9_.-]{3,40})",
    re.IGNORECASE,
)
_HANDLE_AT_RE = re.compile(r"(?<![\w.])@([A-Za-z0-9_.]{3,30})")


def social_handles(text: str) -> set:
    """Nama pengguna akun media sosial yang tertulis di CV (huruf kecil), untuk menyaring keahlian."""
    found = set()
    for pattern in (_HANDLE_URL_RE, _HANDLE_LABEL_RE, _HANDLE_AT_RE):
        found |= {m.group(1).strip("._-").casefold() for m in pattern.finditer(text or "")}
    return {h for h in found if len(h) >= 3}


def is_skill_item(value: str, exclude: Collection[str] = ()) -> bool:
    key = value.strip().casefold()
    if key in _ROLE_ONLY or key in _PLATFORM_ONLY or key in _CITY_SET or key in _STRAY_WORDS or key in exclude:
        return False
    # Username akun yang tergabung dengan kata lain ("kabesma Website") juga bukan keahlian
    if exclude and any(word.strip("._-()") in exclude for word in key.split()):
        return False
    # Nama perusahaan, tahun, atau negara yang ikut terpecah dari baris riwayat kerja
    if re.search(r"\b(?:19|20)\d{2}\b", key) or re.match(r"(?:pt|cv)\.?\s", key) or key in {"indonesia", "singapore", "malaysia"}:
        return False
    return not _SITE_ADDRESS_RE.search(key)


_LEVEL_WORDS = re.compile(
    r"(?i)(?:native|fluent|passive|active|basic|beginner|intermediate|advanced|expert|proficient|"
    r"mahir|menengah|dasar|pemula|aktif|pasif|lancar|good|excellent|conversational|mother\s+tongue)"
)


# Keterangan dalam kurung ("Jira (untuk manajemen tugas)") bukan keahlian
_NOTE_START = re.compile(r"(?i)(?:untuk|for|as|sebagai|dengan|with|using|menggunakan|di|in)\b")


def split_skill_list(line: str) -> List[str]:
    """Memecah daftar keahlian dengan memperhatikan tanda kurung.

    "PHP (Laravel, CodeIgniter, Yii)" menjadi PHP, Laravel, CodeIgniter, Yii; bukan
    "PHP (Laravel" dan "Yii)". Kurung yang tidak berpasangan (baris terpotong) dianggap pemisah.
    """
    # Singkatan bergaris miring (CI/CD, UI/UX) satu keahlian, bukan dua
    line = re.sub(r"\b([A-Z]{1,3})/([A-Z]{1,3})\b", "\\1\x00\\2", line)
    if line.count("(") != line.count(")"):
        # Baris terpotong: kurung tidak berpasangan dianggap pemisah biasa
        return [x.strip().replace("\x00", "/") for x in re.split(r"\s*[,;/()]\s*", line) if x.strip()]
    parts: List[str] = []
    buf = ""
    depth = 0
    for ch in line:
        if ch == "(":
            depth += 1
        elif ch == ")" and depth:
            depth -= 1
        if depth == 0 and ch in ",;/":
            parts.append(buf)
            buf = ""
        else:
            buf += ch
    parts.append(buf)

    out: List[str] = []
    for part in parts:
        m = re.fullmatch(r"\s*([^()]*?)\s*\(([^()]*)\)\s*", part)
        if m:
            if m.group(1).strip():
                out.append(m.group(1))
            # Tingkat kemahiran dalam kurung ("English (Fluent)", "Java (Advanced)") bukan keahlian
            out.extend(
                x for x in re.split(r"\s*[,;/]\s*", m.group(2))
                if not _LEVEL_WORDS.fullmatch(x.strip()) and not _NOTE_START.match(x.strip())
            )
        else:
            out.extend(re.split(r"\s*[()]\s*", part))
    return [x.strip().replace("\x00", "/") for x in out if x.strip()]


def parse_skill_items(section_text: str, exclude: Collection[str] = ()) -> List[str]:
    items: List[str] = []
    for raw_line in section_text.splitlines():
        line = _strip_bullets(raw_line)
        if not line:
            continue
        # Alamat yang ikut terbaca di kolom samping bukan keahlian
        if _SKILL_ADDRESS_RE.search(line):
            continue
        # Kalimat yang terpotong di akhir baris ("... design and") bukan daftar keahlian
        if line.rstrip(" ,;.").split()[-1:] and line.rstrip(" ,;.").split()[-1].lower() in _DANGLING_WORDS:
            continue
        is_bullet = bool(_BULLET_RE.match(raw_line))
        line = SKILL_LABELS.sub(",", line)
        if ":" in line:
            line = line.split(":", 1)[1]
        if "," in line or "/" in line or ";" in line:
            parts = split_skill_list(line)
            # Kalimat yang kebetulan berkoma ("Can analyze, design and implement ...") bukan daftar
            if parts and sum(len(x.split()) for x in parts) / len(parts) > 2.5:
                continue
        elif is_bullet and len(line.split()) <= 4:
            parts = [line]
        else:
            continue
        for part in parts:
            part = part.strip(" .-")
            if 1 <= len(part.split()) <= 5 and 1 < len(part) <= 40 and is_skill_item(part, exclude):
                items.append(part)
    return items
