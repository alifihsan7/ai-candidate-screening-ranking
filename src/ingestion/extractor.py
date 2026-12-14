"""
TIG Recruitment Screening - CV Document Text Extractor & Draft Form Parser
Kode Referensi RFC: SPEC-TIG-2026-RECRUIT-01 (Bab 1 Alur Singkat)
Doktrin: Robust Multi-Format Parsing (PDF/DOCX), Resilient Fallbacks, Draft Form Auto-Fill
"""

from __future__ import annotations
import io
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

import pypdf
import docx

from src.domain.schemas import (
    EducationLevel,
    LanguageTestType,
)
from src.ingestion.profile_links import extract_profile_links
from src.ingestion.cv_parser import (
    MAX_SKILLS,
    strip_company_location,
    normalize_cv_text,
    degree_level_from_text,
    parse_education,
    parse_experiences,
    parse_skill_items,
    CITY_NAMES as _CITY_NAMES,
    social_handles,
    section_of_heading,
    split_sections,
)


EMAIL_REGEX = re.compile(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+")
PHONE_REGEX = re.compile(r"(?:\+62|62|08)[0-9 -]{8,15}")
GPA_REGEX = re.compile(r"(?:ipk|gpa)\s*[:=]?\s*([0-4](?:[.,]\d{1,2})?)", re.IGNORECASE)
# Skor tes bahasa: nama tes, lalu paling banyak 30 karakter non-angka (misalnya
# "-ITP with", ": ", "score of"), lalu skornya. Tahun di depan nama tes tidak ikut.
_YEAR_GAP = r"(?:[^\d\n]{0,30}?(?:19|20)\d{2}(?!\d))?"  # tahun tes boleh di antara nama dan skor
TOEFL_REGEX = re.compile(
    rf"\btoefl\b[\s\-_]*(itp|ibt|pbt|ptp|prediction)?{_YEAR_GAP}[^\d\n]{{0,30}}?(\d{{2,3}})(?!\d)", re.IGNORECASE
)
IELTS_REGEX = re.compile(rf"\bielts\b{_YEAR_GAP}[^\d\n]{{0,30}}?([1-9](?:[.,][05])?)(?![\d])", re.IGNORECASE)
GRADUATION_YEAR_REGEX = re.compile(r"(?:lulus|graduated|graduation)\s*(?:tahun)?\s*[:=]?\s*((?:19|20)\d{2})", re.IGNORECASE)

SALARY_REGEX = re.compile(
    r"(?:gaji|salary)[^\d\n]{0,30}?(\d{1,3}(?:[.,]\d{3})+|\d+(?:[.,]\d+)?)\s*(juta|jt)?",
    re.IGNORECASE,
)
DOMICILE_REGEX = re.compile(r"domisili\s*[:=]?\s*([A-Za-z][A-Za-z ]{1,40}?)\s*(?=[,.;\n]|$)", re.IGNORECASE)

MAJOR_PATTERNS = [
    (("teknik informatika", "informatics engineering"), "Teknik Informatika"),
    (("sistem informasi", "information systems"), "Sistem Informasi"),
    (("ilmu komputer", "computer science"), "Ilmu Komputer"),
    (("sains data", "data science", "statistika", "statistics"), "Sains Data"),
    (("manajemen bisnis", "business management"), "Manajemen Bisnis"),
]

CAMPUS_PATTERNS = [
    (("institut teknologi bandung", "itb"), "Institut Teknologi Bandung"),
    (("universitas gadjah mada", "ugm"), "Universitas Gadjah Mada"),
    (("telkom university", "universitas telkom"), "Universitas Telkom"),
    (("universitas padjadjaran", "unpad"), "Universitas Padjadjaran"),
    (("universitas indonesia",), "Universitas Indonesia"),
]

KNOWN_TECH_SKILLS = [
    "Python", "Golang", "Go", "Java", "JavaScript", "TypeScript", "Node.js", "React",
    "Vue.js", "Angular", "PHP", "Laravel", "PostgreSQL", "MySQL", "MongoDB", "Redis",
    "Docker", "Kubernetes", "AWS", "GCP", "Azure", "CI/CD", "Git", "REST API", "gRPC",
    "GraphQL", "Microservices", "Kafka", "RabbitMQ", "SQL", "Pandas", "NumPy",
    "Tableau", "Power BI", "Data Analysis", "Machine Learning", "TensorFlow", "PyTorch",
    "Scrum", "Agile", "Linux", "HTML", "CSS", "Tailwind", "Next.js", "Nuxt3", "Nuxt.js", "FastAPI", "Django"
]


# Dipakai bila teks tetap tidak terbaca setelah OCR (gambar buram, tulisan tangan, dsb.)
UNREADABLE_CV_MESSAGE = (
    "Isi CV ini tidak dapat dibaca, termasuk dengan OCR. Silakan isi formulir secara manual, "
    "atau unggah CV yang teksnya bisa dipilih (misalnya ekspor ulang dari Canva/Word sebagai PDF biasa)."
)
MIN_READABLE_CHARS = 30


def has_readable_text(text: str) -> bool:
    """True bila teks hasil ekstraksi cukup untuk dibaca (bukan CV gambar/scan)."""
    return sum(ch.isalnum() for ch in text) >= MIN_READABLE_CHARS


def extract_text_from_pdf(source: Union[bytes, str, Path]) -> str:
    """Mengekstrak seluruh teks halaman dari berkas PDF."""
    if isinstance(source, (str, Path)):
        reader = pypdf.PdfReader(str(source))
    else:
        reader = pypdf.PdfReader(io.BytesIO(source))

    extracted_pages: List[str] = []
    for page in reader.pages:
        txt = page.extract_text()
        if txt:
            extracted_pages.append(txt)

    return "\n\n".join(extracted_pages).strip()


def extract_text_from_docx(source: Union[bytes, str, Path]) -> str:
    """Mengekstrak teks paragraf dan tabel dari berkas Word .docx."""
    if isinstance(source, (str, Path)):
        doc = docx.Document(str(source))
    else:
        doc = docx.Document(io.BytesIO(source))

    full_text: List[str] = []
    for p in doc.paragraphs:
        if p.text.strip():
            full_text.append(p.text.strip())

    for table in doc.tables:
        for row in table.rows:
            row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
            if row_text:
                full_text.append(row_text)

    return "\n".join(full_text).strip()


def extract_text_from_file(source: Union[bytes, str, Path], filename: str = "") -> str:
    """Dispatcher ekstraksi teks universal berdasarkan ekstensi berkas."""
    name_lower = filename.lower()
    if isinstance(source, (str, Path)):
        name_lower = Path(source).name.lower()

    if name_lower.endswith(".pdf"):
        return extract_text_from_pdf(source)
    elif name_lower.endswith(".docx") or name_lower.endswith(".doc"):
        return extract_text_from_docx(source)
    else:
        # Default try PDF then fallback to utf-8
        try:
            return extract_text_from_pdf(source)
        except Exception:
            if isinstance(source, bytes):
                return source.decode("utf-8", errors="ignore")
            with open(source, "r", encoding="utf-8", errors="ignore") as f:
                return f.read()


def _parse_expected_salary(cv_text: str) -> Optional[float]:
    """Membaca ekspektasi gaji bulanan (IDR) bila CV menyebutnya secara eksplisit."""
    match = SALARY_REGEX.search(cv_text)
    if not match:
        return None
    number, unit = match.group(1), match.group(2)
    if unit:
        value = float(number.replace(",", "."))
        return value * 1_000_000
    value = float(re.sub(r"[.,]", "", number))
    # Angka di bawah 100 ribu tanpa satuan tidak masuk akal sebagai gaji bulanan
    return value if value >= 100_000 else None


ROLE_WORDS = re.compile(
    r"\b(?:developer|engineer|engineering|analyst|manager|designer|intern|staff|specialist|consultant|"
    r"programmer|officer|administrator|admin|lead|scientist|architect|curriculum|vitae|resume)\b",
    re.IGNORECASE,
)
TOEIC_REGEX = re.compile(rf"\btoeic\b{_YEAR_GAP}[^\d\n]{{0,30}}?(\d{{2,3}})(?!\d)", re.IGNORECASE)


# Kata label dan nama tempat: baris yang memuatnya bukan nama orang ("Hubungi Bandung", "Jawa Barat")
NOT_NAME_WORDS = re.compile(
    r"\b(?:hubungi|kontak|contact|profil|profile|tentang|about|alamat|address|telepon|telp|phone|email|"
    r"whatsapp|linkedin|github|portfolio|portofolio|pendidikan|education|pengalaman|experience|keahlian|"
    r"skills?|bahasa|languages?|ringkasan|summary|objective|sertifikasi|sertifikat|kota|kabupaten|indonesia|"
    r"jawa|sumatera|kalimantan|sulawesi|papua|bali|banten|jakarta|bandung|surabaya|yogyakarta|semarang|"
    r"medan|malang|bekasi|depok|tangerang|bogor)\b",
    re.IGNORECASE,
)


# Kata yang tidak pernah menjadi bagian nama orang (judul profesi dan teknologi di baris judul CV)
_NOT_NAME_TOKENS = {s.lower() for s in KNOWN_TECH_SKILLS} | {
    "full-stack", "fullstack", "stack", "development", "software", "web", "mobile", "frontend", "front-end",
    "backend", "back-end", "it", "teknik", "informatika", "fresh", "graduate", "s", "o", "f", "t", "w", "a",
}
_SEGMENT_SPLIT = re.compile(r"\s*[|,/•·;:()\[\]]\s*|\s+-\s+")


def _name_like(words: List[str]) -> bool:
    head = " ".join(words)
    return (
        2 <= len(words) <= 4
        and all(w.replace("'", "").replace("-", "").replace(".", "").isalpha() for w in words)
        # Nama ditulis berhuruf kapital; titik hanya untuk inisial ("M."), bukan akhir kalimat
        and all(w[:1].isupper() for w in words)
        and all(not w.endswith(".") or len(w) <= 2 for w in words)
        and sum(1 for w in words if len(w.strip(".")) >= 3) >= 2
        and not any(w.lower() in _NOT_NAME_TOKENS for w in words)
        and not section_of_heading(head)
        and not ROLE_WORDS.search(head)
        and not NOT_NAME_WORDS.search(head)
    )


def _name_candidates(lines: List[str]) -> List[str]:
    """Baris utuh yang berbentuk nama (2-4 kata huruf)."""
    found = []
    for line in lines:
        head = re.sub(r"^#+\s*", "", line).split(",")[0].strip()
        if _name_like(head.split()):
            found.append(head)
    return found


def _name_segments(lines: List[str]) -> List[Tuple[int, List[str]]]:
    """Potongan baris yang dipisah email, tautan, angka, dan tanda baca; tiap potongan daftar kata."""
    found: List[Tuple[int, List[str]]] = []
    for idx, line in enumerate(lines):
        clean = EMAIL_REGEX.sub(" | ", re.sub(r"^#+\s*", "", line))
        clean = re.sub(r"https?://\S+|www\.\S+|\S*\d\S*", " | ", clean)
        for segment in _SEGMENT_SPLIT.split(clean):
            if segment.split():
                found.append((idx, segment.split()))
    return found


_NAME_LEAD_STOP = {"i", "im", "i'm", "saya", "nama", "name", "hi", "hello", "halo", "mr", "mrs", "ms", "dr"}


def _extend_name(tokens: List[str], start: int, size: int) -> List[str]:
    """Memperluas potongan nama ke kata bernama di kiri dan kanannya (maksimal 4 kata)."""
    def ok(word: str) -> bool:
        bare = word.replace("'", "").replace("-", "").replace(".", "")
        return (bare.isalpha() and word[:1].isupper() and (len(bare) >= 2 or word.endswith("."))
                and word.lower() not in _NOT_NAME_TOKENS
                and word.lower().replace("'", "") not in _NAME_LEAD_STOP and not NOT_NAME_WORDS.search(word)
                and not ROLE_WORDS.search(word) and not section_of_heading(word))
    lo, hi = start, start + size
    while hi < len(tokens) and hi - lo < 4 and ok(tokens[hi]):
        hi += 1
    while lo > 0 and hi - lo < 4 and ok(tokens[lo - 1]):
        lo -= 1
    return tokens[lo:hi]


def _email_keys(lines: List[str]) -> str:
    """Huruf dari semua alamat email di CV (bagian lokal dan domain tanpa akhiran), untuk mencocokkan nama."""
    keys = []
    for address in EMAIL_REGEX.findall("\n".join(lines)):
        local, _, domain = address.lower().partition("@")
        keys.append(re.sub(r"[^a-z]", "", local))
        keys.append(re.sub(r"[^a-z]", "", domain.rsplit(".", 2)[0]))
    return " ".join(keys)


def _email_hits(words: List[str], key: str) -> int:
    hits = 0
    for word in words:
        w = re.sub(r"[^a-z]", "", word.lower())
        # "rizaal" di email tetap cocok dengan "Rizal": cukup empat huruf awal
        if len(w) >= 3 and (w in key or (len(w) >= 4 and w[:4] in key)):
            hits += 1
    return hits


def _guess_name(lines: List[str], email: str, headings: Optional[List[str]] = None) -> str:
    """Nama: potongan teks yang katanya cocok dengan alamat email, judul berbentuk nama, atau baris wajar di awal CV.

    Nama tidak pernah ditebak dari email saja (G-02); yang diambil selalu teks yang tertulis di CV.
    """
    head = lines[:80]
    key = _email_keys(lines[:150]) or re.sub(r"[^a-z]", "", (email or "").split("@")[0].lower())
    if key:
        # Nama besar yang terpecah ke dua baris ("AHMAD" lalu "HABIBUL ULUM") dibaca sebagai satu nama
        paired = [f"{a} {b}" for a, b in zip(head[:12], head[1:13]) if len((a + " " + b).split()) <= 4]
        segments = _name_segments(head) + [(i, c.split()) for i, c in enumerate(_name_candidates(paired))]
        best: List[str] = []
        best_score = (0, 0, 0)
        for idx, tokens in segments:
            for size in (4, 3, 2):
                for i in range(len(tokens) - size + 1):
                    words = tokens[i:i + size]
                    if not _name_like(words):
                        continue
                    hits = _email_hits(words, key)
                    # Utamakan yang paling banyak cocok, lalu yang paling sedikit kata lebihnya, lalu yang paling atas
                    score = (hits, -(size - hits), -idx)
                    if hits >= max(2, size - 1) and score > best_score:
                        best, best_score = _extend_name(tokens, i, size), score
        if best:
            return " ".join(best).title()
    # Tanpa kecocokan email: judul berbentuk nama di bagian atas CV, lalu baris wajar di lima baris pertama
    for found in (_name_candidates(headings or []), _name_candidates(lines[:5])):
        if found:
            return found[0].title()
    return ""


def _known_skills(text: str) -> List[str]:
    found = []
    lower = text.lower()
    for skill in KNOWN_TECH_SKILLS:
        if skill == "Go":
            # "go" adalah kata umum dalam bahasa Inggris; hanya "Go" berhuruf kapital
            if re.search(r"(?<![\w.])Go(?![\w.])", text):
                found.append(skill)
        elif re.search(r"(?<![\w.])" + re.escape(skill.lower()) + r"(?![\w])", lower):
            found.append(skill)
    return found


BASED_IN_REGEX = re.compile(
    r"(?:based\s+in|living\s+in|located\s+in|lives\s+in|berdomisili\s+di|domisili\s+di|tinggal\s+di|bertempat\s+tinggal\s+di)"
    r"\s+([A-Z][^\n.;|()]{1,60})",
    re.IGNORECASE,
)
REGION_REGEX = re.compile(r"\b(?:Kota|Kabupaten|Kab\.)\s+([A-Z][a-z]+(?:\s+(?:Utara|Selatan|Barat|Timur|Pusat|Tengah))?)")
CITY_TAIL_REGEX = re.compile(r"[,|]\s*([A-Z][a-z]+(?:\s+(?:Utara|Selatan|Barat|Timur|Pusat|Tengah))?)\s*(?:,\s*(?:Indonesia|[A-Z][a-z]+(?:\s[A-Z][a-z]+)?))?\s*$")


# Kota besar dan kabupaten yang sering muncul di kepala CV. Hanya dipakai di baris kontak dan baris lokasi
# paling atas CV, supaya nama kampus atau kantor di bagian lain tidak terbaca sebagai domisili.
_REGION_WORDS = (
    "indonesia", "jawa barat", "jawa tengah", "jawa timur", "dki jakarta", "banten", "di yogyakarta",
    "bali", "sumatera utara", "sumatera selatan", "sumatera barat", "lampung", "riau", "kalimantan timur",
    "kalimantan selatan", "kalimantan barat", "sulawesi selatan", "sulawesi utara", "west java", "central java",
    "east java", "kota", "kab", "kabupaten", "id",
)
_CITY_RE = re.compile(
    r"(?<![A-Za-z])(" + "|".join(re.escape(c) for c in _CITY_NAMES) + r")(?![A-Za-z])", re.IGNORECASE
)
_CANON_CITY = {c.casefold(): c for c in _CITY_NAMES}
# Telepon seluler Indonesia atau internasional; rentang tahun ("2022 - 2023") bukan telepon
_PHONE_LIKE = r"(?<![\d/])(?:\+\d{1,3}[\s.-]?\(?\d|\(?\+?62\)?[\s.-]?\d|0\d)[\d\s().-]{7,14}\d(?![\d])"
_CONTACT_LINE = re.compile(
    r"@|" + _PHONE_LIKE + r"|linkedin|github|\b(?:alamat|address|domisili|lokasi|location)\b", re.IGNORECASE
)
_DATE_RANGE_LINE = re.compile(
    r"(?:19|20)\d{2}\s*[-–—]\s*(?:(?:19|20)\d{2}|present|now|sekarang|saat\s+ini|current)\b", re.IGNORECASE
)
_HEADER_LINES = 20


_ADDRESS_MARK = re.compile(r"\b(?:jl|jln|jalan|gg|gang)\b\.?|\brt\b\.?\s*/?\s*\d|\brw\b\.?\s*\d|\b\d{5}\b", re.IGNORECASE)
_CONTACT_HEADING = re.compile(r"^\W*(?:contact|kontak|hubungi|personal\s+(?:info|details?))\b", re.IGNORECASE)


def _is_location_line(line: str) -> bool:
    """Baris yang isinya hanya kota dan wilayah, misalnya "Bandung, Jawa Barat"."""
    pieces = [p.strip().casefold() for p in re.split(r"[,|/•·]", re.sub(r"[^\w\s,|/•·.]", " ", line)) if p.strip()]
    return bool(pieces) and all(
        _CITY_RE.fullmatch(p) or p in _REGION_WORDS or re.sub(r"^(?:kota|kab\.?|kabupaten)\s+", "", p) in _CANON_CITY
        for p in pieces
    )


def _header_city(text: str) -> str:
    """Kota dari baris kontak, baris alamat, atau baris lokasi di kepala CV.

    Contoh: "a@b.com | 0812... | Bandung", "Jl. Mawar 1, Bogor, 16111", "Bandung, Jawa Barat" di bawah
    judul CONTACT. Lokasi kantor, tempat lahir, dan kampus tidak dibaca. Bila baris-baris itu menyebut lebih
    dari satu kota, hasilnya kosong (tidak menebak).
    """
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    contact_zone = set()
    for n, line in enumerate(lines):
        if _CONTACT_HEADING.match(line):
            contact_zone.update(range(n + 1, n + 8))
    cities = {}
    for n, line in enumerate(lines):
        if len(line) > 160 or not _CITY_RE.search(line) or _DATE_RANGE_LINE.search(line):
            continue
        found = [m.group(1) for m in _CITY_RE.finditer(line)]
        in_header = n < _HEADER_LINES
        if _ADDRESS_MARK.search(line) and (in_header or n in contact_zone):
            picked = found[-1:]  # kota biasanya di akhir alamat
        elif _is_location_line(line) and (in_header or n in contact_zone):
            picked = found
        elif in_header and _CONTACT_LINE.search(line):
            picked = found
        else:
            continue
        for city in picked:
            cities.setdefault(city.casefold(), _CANON_CITY[city.casefold()])
    return next(iter(cities.values())) if len(cities) == 1 else ""


def _guess_domicile(text: str) -> str:
    """Kota domisili hanya bila tertulis: "Domisili: X", "based in X", atau alamat dengan "Kota/Kab. X".

    Kota disalin dari CV; kandidat tetap meninjau. Tidak menebak dari nama kampus atau kantor.
    """
    match = DOMICILE_REGEX.search(text)
    if match:
        city = re.sub(r"(?i)^(?:saat\s+ini|sekarang|kini|di|:)\s*", "", match.group(1).strip())
        city = re.sub(r"(?i)^(?:saat\s+ini|sekarang|kini|di)\s+", "", city).strip()
        if city:
            return city
    # Kalimat yang membungkus baris: "based in Cipinang" lalu "Murara, Jakarta"
    flat = re.sub(r"(?<=[\w,])[ \t]*\n(?=[A-Z])", " ", text)
    match = BASED_IN_REGEX.search(flat)
    if match:
        parts = [p.strip(" ,") for p in match.group(1).split(",") if p.strip(" ,")]
        parts = [p for p in parts if p.lower() != "indonesia"]
        if parts:
            return parts[-1]
    # Alamat: ambil penyebutan kota/kabupaten terakhir (biasanya alamat saat ini)
    regions = [m.group(1) for line in text.splitlines() if re.search(r"(?i)\b(alamat|address|domisili|jl\.?|jalan)\b", line)
               for m in REGION_REGEX.finditer(line)]
    if regions:
        return regions[-1]
    return _header_city(text)


def _dedupe(items: List[str], limit: int) -> List[str]:
    seen = set()
    out = []
    for item in items:
        key = item.lower()
        if key not in seen:
            seen.add(key)
            out.append(item)
    return out[:limit]


def _empty_education() -> Dict[str, Any]:
    return {"institution_name": "", "degree_level": "", "major": "", "gpa": None, "graduation_year": None}


def _legacy_education(text: str) -> Dict[str, Any]:
    """Pendidikan dari CV tanpa nama institusi yang dikenali, memakai pola lama."""
    edu = _empty_education()
    lower = text.lower()
    edu["degree_level"] = degree_level_from_text(text)
    for keywords, label in MAJOR_PATTERNS:
        if any(re.search(r"\b" + re.escape(k) + r"\b", lower) for k in keywords):
            edu["major"] = label
            break
    for keywords, label in CAMPUS_PATTERNS:
        if any(re.search(r"\b" + re.escape(k) + r"\b", lower) for k in keywords):
            edu["institution_name"] = label
            break
    gpa_match = GPA_REGEX.search(text)
    if gpa_match:
        value = float(gpa_match.group(1).replace(",", "."))
        if 0.0 <= value <= 4.0:
            edu["gpa"] = value
    grad = GRADUATION_YEAR_REGEX.search(text)
    if grad:
        edu["graduation_year"] = int(grad.group(1))
    return edu


def parse_cv_text_to_draft_form(
    cv_text: str,
    application_id: str = "APP-DRAFT",
    vacancy_id: str = "VAC-001"
) -> Dict[str, Any]:
    """Menyusun draf formulir dari teks CV untuk ditinjau kandidat.

    Teks bisa berupa Markdown dari Docling atau teks biasa. Kolom yang tidak
    ditemukan dibiarkan kosong (None / "" / []), tidak pernah diisi nilai
    karangan.
    """
    # Tautan dibaca dari teks asli: normalisasi membuang alamat di balik tautan Markdown Docling
    profile_links = extract_profile_links(cv_text)
    cv_text = normalize_cv_text(cv_text)
    raw_lines = [ln.strip() for ln in cv_text.split("\n") if ln.strip() and not ln.strip().startswith("<!--")]
    # Judul di bagian atas CV (Markdown "## ..."), kandidat nama bila email tidak membantu
    top_headings = [re.sub(r"^#+\s*", "", ln) for ln in raw_lines[:40] if ln.startswith("#")]
    lines = [re.sub(r"^#+\s*", "", ln).strip() for ln in raw_lines]
    plain = "\n".join(lines)
    sections = split_sections(cv_text)
    found: List[str] = []

    # 1. Kontak dan nama (dikarantina saat lamaran dikirim)
    emails = EMAIL_REGEX.findall(plain)
    email = emails[0] if emails else ""
    phones = PHONE_REGEX.findall(plain)
    phone = phones[0].strip().replace(" ", "").replace("-", "") if phones else ""
    if phone.startswith("+62"):
        phone = "0" + phone[3:]
    elif phone.startswith("62"):
        phone = "0" + phone[2:]
    candidate_name = _guess_name(lines, email, top_headings)
    for key, value in (("full_name", candidate_name), ("email_address", email), ("phone_number", phone)):
        if value:
            found.append(key)
    if profile_links:
        found.append("social_media_links")

    # 2. Pendidikan
    edu_entries = parse_education(sections.get("education") or plain)
    educations: List[Dict[str, Any]] = []
    education_sources: List[str] = [entry.source_text for entry in edu_entries]
    for entry in edu_entries:
        edu = {
            "institution_name": entry.institution_name,
            "degree_level": entry.degree_level,
            "major": entry.major,
            "gpa": entry.gpa,
            "graduation_year": entry.graduation_year,
        }
        if not edu["major"]:
            edu["major"] = _legacy_education(entry.source_text)["major"]
        educations.append(edu)
    if not educations:
        legacy = _legacy_education(plain)
        educations = [legacy]
        education_sources = []
    if len(educations) == 1 and educations[0]["gpa"] is None:
        educations[0]["gpa"] = _legacy_education(plain)["gpa"]
    for i, edu in enumerate(educations):
        for key, value in edu.items():
            if value not in (None, ""):
                found.append(f"educations.{i}.{key}")

    # 3. Pengalaman kerja
    experiences = [
        {
            "company_name": strip_company_location(e.company_name),
            "job_title": e.job_title,
            "duration_months": e.duration_months,
            "job_scope_description": e.job_scope_description,
        }
        for e in parse_experiences(sections.get("experience", ""))
    ]
    if experiences:
        found.append("experiences")

    # 4. Keahlian
    skills = _dedupe(parse_skill_items(sections.get("skills", ""), social_handles(plain)) + _known_skills(plain), MAX_SKILLS)
    if skills:
        found.append("skills")

    # 5. Sertifikat bahasa
    languages: List[Dict[str, Any]] = []
    toefl = TOEFL_REGEX.search(plain)
    if toefl:
        kind = (toefl.group(1) or "").lower()
        test_type = LanguageTestType.TOEFL_IBT if kind == "ibt" else LanguageTestType.TOEFL_ITP
        score = float(toefl.group(2))
        # Rentang wajar: ITP/PBT 310-677, iBT 0-120
        if (test_type is LanguageTestType.TOEFL_IBT and score <= 120) or 310 <= score <= 677:
            languages.append({"test_type": test_type.value, "score": score})
    for regex, test_type, low, high in (
        (IELTS_REGEX, LanguageTestType.IELTS, 1.0, 9.0),
        (TOEIC_REGEX, LanguageTestType.TOEIC, 10.0, 990.0),
    ):
        match = regex.search(plain)
        if match:
            score = float(match.group(1).replace(",", "."))
            if low <= score <= high:
                languages.append({"test_type": test_type.value, "score": score})
    if languages:
        found.append("languages")

    # 6. Preferensi (hanya bila ditulis eksplisit di CV)
    expected_salary = _parse_expected_salary(plain)
    if expected_salary is not None:
        found.append("preference.expected_salary")
    domicile = _guess_domicile(plain)
    if domicile:
        found.append("preference.current_domicile")

    return {
        "application_id": application_id,
        "vacancy_id": vacancy_id,
        "full_name": candidate_name,
        "email_address": email,
        "phone_number": phone,
        "social_media_links": profile_links,
        "is_fresh_graduate": False,
        "educations": educations,
        "experiences": experiences,
        "portfolios": [],
        "skills": skills,
        "languages": languages,
        "preference": {
            "expected_salary": expected_salary,
            "current_domicile": domicile,
            "willing_to_relocate": True,
        },
        "priority_choice": None,
        "autofilled_fields": found,
        "autofill_notes": [],
        # Internal: teks asal tiap entri pendidikan untuk pengecekan Jev; dibuang sebelum dikirim ke klien
        "_education_sources": education_sources,
    }
