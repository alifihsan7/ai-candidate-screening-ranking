"""
Gerbang data pribadi untuk permintaan ke Jev.

Rule Screening Bagian 5: usia/tanggal lahir, jenis kelamin, agama, kontak, dan
media sosial tidak digunakan dalam penilaian, jadi tidak pernah dikirim ke Jev.

Data yang dikirim ke Jev disusun dari daftar izin: hanya kolom yang disebut di
`ALLOWED_STATE_SCHEMA` yang diambil dari formulir. Kolom lain (nama, kontak,
tanggal lahir, tahun lulus, tanggal kerja, URL proyek, dan apa pun
yang ditambahkan ke skema formulir di kemudian hari) tidak ikut, tanpa perlu
didaftarkan sebagai kolom terlarang.

`JevState` hanya dibuat oleh `build_jev_state`, sehingga klien Jev tidak bisa
menerima dict mentah dari formulir.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Mapping, Optional

from src.domain.schemas import CandidateFormSubmission


class PiiLeakError(ValueError):
    """Data yang akan dikirim ke Jev memuat kolom atau isi yang tidak diizinkan."""


REDACTED = "[dihapus]"

# Urutan penting: email dan URL dihapus lebih dulu agar sisa domain atau
# angka di dalamnya tidak dikenali sebagai pola lain.
_EMAIL = re.compile(r"[A-Za-z0-9_.+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+")
# Domain tanpa skema hanya dianggap URL bila punya path, berupa situs media
# sosial, atau berakhiran .com/.co.id (huruf kecil), supaya nama teknologi seperti
# "ASP.NET" atau "socket.io" tidak ikut terhapus.
_URL = re.compile(
    r"(?i:https?://|www\.)\S+"
    r"|\b(?:[A-Za-z0-9-]+\.)+(?i:com|co\.id|id|net|org|io|dev|me|app|ai)/\S*"
    r"|\b(?i:linkedin|github|gitlab|instagram|facebook|twitter|tiktok|medium|behance|dribbble)\.com\b\S*"
    r"|\b[a-z0-9-]+\.(?:com|co\.id|my\.id|web\.id)\b"
)
_NIK = re.compile(r"(?<!\d)\d{16}(?!\d)")
# "+(62) 853 ...", "(62) 853 ...", "+62 853 ...", "0853.1111.2222"
_PHONE = re.compile(r"(?<![\w+])(?:\+?\(\+?62\)|\+?62|0)[\s.-]?8\d(?:[\s.-]?\d){6,11}(?!\d)")
_INTL_PHONE = re.compile(r"(?<!\w)\+\(?\d{1,3}\)?(?:[\s.-]?\d){7,14}(?!\d)")
# Telepon rumah/kantor: "(021) 555 1234", "(022)-7654321", "021-5551234"
_LANDLINE = re.compile(r"(?<![\w(])\(\s?0[2-9]\d{1,2}\s?\)[\s.-]?\d{3,4}[\s.-]?\d{3,5}(?!\d)"
                       r"|(?<![\w-])0[2-9]\d{1,2}-\d{6,8}(?![\w-])")
_HANDLE = re.compile(r"(?<![\w.])@[A-Za-z0-9_.]{2,30}")

_SCRUB_PATTERNS = (_EMAIL, _URL, _NIK, _PHONE, _INTL_PHONE, _HANDLE, _LANDLINE)


def scrub_free_text(text: str) -> str:
    """Menghapus email, URL, NIK, nomor telepon, dan akun media sosial dari teks bebas (P-04)."""
    cleaned = text
    for pattern in _SCRUB_PATTERNS:
        cleaned = pattern.sub(REDACTED, cleaned)
    return cleaned


def find_contact_patterns(text: str) -> List[str]:
    """Mengembalikan nama pola kontak yang masih ditemukan di teks."""
    names = ("email", "url", "nik", "telepon", "telepon_internasional", "akun_media_sosial", "telepon_rumah")
    return [name for name, pattern in zip(names, _SCRUB_PATTERNS) if pattern.search(text)]


# Struktur data yang boleh dikirim ke Jev. dict = objek dengan kunci tetap,
# [x] = daftar berisi x, str/int/float/bool = nilai skalar.
ALLOWED_STATE_SCHEMA: Dict[str, Any] = {
    # Centang "fresh graduate" di formulir (Rule Bagian 2, kriteria pengalaman)
    "lulusan_baru": bool,
    # "kampus" hanya diisi bila tier kampus ikut dinilai (Rule Bagian 4)
    "pendidikan": [{"jenjang": str, "jurusan": str, "ipk": float, "kampus": str}],
    "pengalaman": [{"perusahaan": str, "jabatan": str, "durasi_bulan": int, "uraian": str}],
    "proyek": [{"nama": str, "peran": str, "teknologi": [str]}],
    "keahlian": [str],
    "bahasa": [{"jenis_tes": str, "skor": float, "nama_tes": str, "level_tes": str}],
    "preferensi": {"gaji_diharapkan": float, "domisili_kota": str, "bersedia_ditempatkan": bool},
}


# Data untuk pengecekan isian formulir hasil ekstraksi CV (sebelum lamaran
# dikirim). Hanya entri pengalaman dan pendidikan yang sudah dibersihkan.
EXTRACTION_STATE_SCHEMA: Dict[str, Any] = {
    "pengalaman": [{"jabatan": str, "perusahaan": str, "durasi_bulan": int, "uraian": str}],
    "pendidikan": [{"teks": str}],
}

# Potongan teks CV untuk pengekstrak AI generatif. Hanya bagian yang dibutuhkan
# formulir; bagian kepala, profil, kontak, dan organisasi tidak ikut.
CV_TEXT_STATE_SCHEMA: Dict[str, Any] = {
    "pengalaman": str,
    "pendidikan": str,
    "keahlian": str,
    "sertifikat": str,
    "bahasa": str,
    "proyek": str,
    # CV tanpa judul bagian yang dikenali: seluruh teks setelah disaring ketat
    "teks_cv": str,
}

SCHEMAS: Dict[str, Dict[str, Any]] = {
    "penilaian": ALLOWED_STATE_SCHEMA,
    "ekstraksi": EXTRACTION_STATE_SCHEMA,
    "teks_cv": CV_TEXT_STATE_SCHEMA,
}

# Baris yang menyebut data Rule Bagian 5 dibuang dari potongan teks CV
# Usia di tengah kalimat ("a 27-year-old developer", "berusia 25 tahun"): frasanya dihapus, kalimatnya tetap
_AGE_PHRASE = re.compile(
    r"\b\d{1,2}\s*[-–—]?\s*(?:years?|yrs?|y\.?o\.?)\s*[-–—]?\s*old\b|\b\d{1,2}\s*[-–—]?\s*y\.?o\b"
    r"|\b(?:berusia|berumur|usia|umur|aged?)\s*:?\s*\d{1,2}(?:\s*(?:tahun|thn|th|years?))?\b",
    re.IGNORECASE,
)
# Baris pendek yang hanya berisi jenis kelamin, agama, status nikah, atau kewarganegaraan ("Male", "Islam").
# Hanya baris pendek, agar "Universitas Islam Indonesia" atau "Single Page Application" tidak ikut terbuang.
_PERSONAL_WORD_LINE = re.compile(
    r"^\W*(?:male|female|laki[-\s]?laki|perempuan|pria|wanita|islam|muslim|moslem|kristen|protestan|katolik|catholic|"
    r"christian|hindu|buddha|budha|konghucu|single|married|menikah|belum\s+menikah|lajang|kawin|belum\s+kawin|"
    r"wni|indonesian)(?:\W+(?:male|female|islam|muslim|single|married|menikah|lajang|wni|indonesian))*\W*$",
    re.IGNORECASE,
)

_SENSITIVE_LINE = re.compile(
    r"\b(?:lahir|tanggal\s+lahir|tempat\s*,?\s*tanggal\s+lahir|date\s+of\s+birth|birth|usia|umur|age"
    r"|agama|religion|jenis\s+kelamin|gender|sex|status\s+(?:pernikahan|perkawinan)|marital|alamat|address)\b",
    re.IGNORECASE,
)

# Baris alamat tanpa label (Jl., RT/RW, kecamatan, kabupaten, kode pos)
_ADDRESS_LINE = re.compile(
    r"\b(?:jl|jln|jalan|gg|gang|perum|perumahan|komplek|blok)\.?\s|\brt\.?\s*\d|\brw\.?\s*\d"
    r"|\b(?:kec|kecamatan|kel|kelurahan|desa|kab|kabupaten)\.?\s|\bkode\s+pos\b",
    re.IGNORECASE,
)
_MONTH_WORDS = (
    "jan|januari|january|feb|februari|february|mar|maret|march|apr|april|mei|may|jun|juni|june|jul|juli|july"
    "|agu|agustus|aug|august|sep|september|okt|oktober|oct|october|nov|november|des|desember|dec|december"
)
# Tanggal lengkap (hari bulan tahun) di teks tanpa judul bagian biasanya tanggal lahir
_FULL_DATE = re.compile(
    rf"\b\d{{1,2}}\s+(?:{_MONTH_WORDS})\.?\s+(?:19|20)\d{{2}}\b|\b\d{{1,2}}[/-]\d{{1,2}}[/-](?:19|20)\d{{2}}\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class JevState:
    """Data kandidat yang sudah melewati gerbang. Dibuat hanya lewat fungsi build_* di modul ini."""

    data: Dict[str, Any]
    _token: object = field(repr=False, compare=False)
    schema: str = "penilaian"

    def __post_init__(self) -> None:
        if self._token is not _GATE_TOKEN:
            raise PiiLeakError("JevState hanya boleh dibuat oleh build_jev_state().")


_GATE_TOKEN = object()


def _text(value: Optional[str]) -> str:
    return scrub_free_text(value or "").strip()


def _language_entry(lang: Any) -> Dict[str, Any]:
    entry: Dict[str, Any] = {"jenis_tes": lang.test_type.value}
    if lang.score is not None:
        entry["skor"] = float(lang.score)
    # Nama dan level hanya ada untuk jenis OTHER; kunci dihilangkan bila kosong
    name = _text(lang.test_name)
    if name:
        entry["nama_tes"] = name
    level = _text(lang.level)
    if level:
        entry["level_tes"] = level
    return entry


def build_jev_state(submission: CandidateFormSubmission, *, include_campus: bool = False) -> JevState:
    """Menyusun data untuk Jev dari daftar izin dan memvalidasinya.

    `include_campus` hanya True untuk lowongan reguler yang punya daftar tier
    kampus; di luar itu nama kampus tidak berpengaruh pada skor (Rule Bagian 4)
    sehingga tidak dikirim.
    """
    educations = []
    for edu in submission.educations:
        item: Dict[str, Any] = {
            "jenjang": edu.degree_level.value,
            "jurusan": _text(edu.major),
        }
        # SMA/SMK tidak punya IPK; kolom yang kosong tidak dikirim, bukan diisi angka
        if edu.gpa is not None:
            item["ipk"] = float(edu.gpa)
        if include_campus:
            item["kampus"] = _text(edu.institution_name)
        educations.append(item)

    data: Dict[str, Any] = {
        "lulusan_baru": bool(submission.is_fresh_graduate),
        "pendidikan": educations,
        "pengalaman": [
            {
                "perusahaan": _text(exp.company_name),
                "jabatan": _text(exp.job_title),
                "durasi_bulan": int(exp.duration_months),
                "uraian": _text(exp.job_scope_description),
            }
            for exp in submission.experiences
        ],
        "proyek": [
            {
                "nama": _text(p.project_name),
                "peran": _text(p.role_description),
                "teknologi": [_text(t) for t in p.technologies_used],
            }
            for p in submission.portfolios
        ],
        "keahlian": [_text(s) for s in submission.skills],
        "bahasa": [_language_entry(lang) for lang in submission.languages],
        "preferensi": {
            "gaji_diharapkan": float(submission.preference.expected_salary),
            "domisili_kota": _text(submission.preference.current_domicile),
            "bersedia_ditempatkan": bool(submission.preference.willing_to_relocate),
        },
    }
    assert_state_allowed(data)
    return JevState(data=data, _token=_GATE_TOKEN)


def assert_state_allowed(data: Any, schema: str = "penilaian") -> None:
    """Memastikan data hanya berisi kunci dari daftar izin dan tidak memuat pola kontak."""
    _check(data, SCHEMAS[schema], "state")


def build_extraction_state(
    experiences: List[Dict[str, Any]],
    education_texts: List[str],
    *,
    remove_terms: Optional[List[str]] = None,
) -> JevState:
    """Data untuk Jev saat memeriksa isian hasil ekstraksi CV.

    `remove_terms` (misalnya kata-kata nama kandidat) dihapus dari teks bebas.
    """
    terms = [t for t in (remove_terms or []) if len(t) >= 3]

    def clean(text: Optional[str]) -> str:
        out = _text(text)
        for term in terms:
            out = re.sub(rf"\b{re.escape(term)}\b", REDACTED, out, flags=re.IGNORECASE)
        return out

    data: Dict[str, Any] = {
        "pengalaman": [],
        "pendidikan": [{"teks": clean(t)} for t in education_texts],
    }
    for exp in experiences:
        item: Dict[str, Any] = {
            "jabatan": clean(exp.get("job_title")),
            "perusahaan": clean(exp.get("company_name")),
            "uraian": clean(exp.get("job_scope_description")),
        }
        if isinstance(exp.get("duration_months"), int):
            item["durasi_bulan"] = exp["duration_months"]
        data["pengalaman"].append(item)
    assert_state_allowed(data, "ekstraksi")
    return JevState(data=data, _token=_GATE_TOKEN, schema="ekstraksi")


def build_cv_text_state(sections: Mapping[str, str], *, remove_terms: Optional[List[str]] = None) -> JevState:
    """Potongan teks CV per bagian, tanpa kontak, nama kandidat, dan baris data terlarang."""
    terms = [t for t in (remove_terms or []) if len(t) >= 3]
    data: Dict[str, Any] = {}
    for key in CV_TEXT_STATE_SCHEMA:
        raw = sections.get(key, "")
        if not raw.strip():
            continue
        lines = [
            _AGE_PHRASE.sub(REDACTED, ln)
            for ln in raw.splitlines()
            if not _SENSITIVE_LINE.search(ln) and not _ADDRESS_LINE.search(ln) and not _PERSONAL_WORD_LINE.match(ln)
        ]
        if key == "teks_cv":
            lines = [ln for ln in lines if not _FULL_DATE.search(ln)]
        text = scrub_free_text("\n".join(lines))
        for term in terms:
            text = re.sub(rf"\b{re.escape(term)}\b", REDACTED, text, flags=re.IGNORECASE)
        # Baris yang tinggal berisi tanda "[dihapus]" tidak berguna dan dibuang
        kept = [ln for ln in text.splitlines() if re.sub(r"\[dihapus\]|[\W_]", "", ln)]
        text = "\n".join(kept)
        if text.strip():
            data[key] = text
    assert_state_allowed(data, "teks_cv")
    return JevState(data=data, _token=_GATE_TOKEN, schema="teks_cv")


def _check(value: Any, schema: Any, path: str) -> None:
    if isinstance(schema, dict):
        if not isinstance(value, Mapping):
            raise PiiLeakError(f"{path}: harus berupa objek")
        extra = set(value) - set(schema)
        if extra:
            raise PiiLeakError(f"{path}: kunci tidak diizinkan {sorted(extra)}")
        for key, sub_schema in schema.items():
            if key in value:
                _check(value[key], sub_schema, f"{path}.{key}")
    elif isinstance(schema, list):
        if not isinstance(value, list):
            raise PiiLeakError(f"{path}: harus berupa daftar")
        for idx, item in enumerate(value):
            _check(item, schema[0], f"{path}[{idx}]")
    elif schema is str:
        if not isinstance(value, str):
            raise PiiLeakError(f"{path}: harus berupa teks")
        leaked = find_contact_patterns(value)
        if leaked:
            raise PiiLeakError(f"{path}: memuat pola kontak {leaked}")
    elif schema is bool:
        if not isinstance(value, bool):
            raise PiiLeakError(f"{path}: harus berupa boolean")
    elif schema in (int, float):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise PiiLeakError(f"{path}: harus berupa angka")
    else:  # pragma: no cover - skema internal
        raise PiiLeakError(f"{path}: skema tidak dikenal")
