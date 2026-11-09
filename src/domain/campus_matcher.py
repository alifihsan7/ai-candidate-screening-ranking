"""
TIG Recruitment Screening - Campus Tier Resolver & Semantic Matcher
Kode Referensi RFC: SPEC-TIG-2026-RECRUIT-01
Doktrin: Anti-Slop, Pure Deterministic, High Performance, Zero External Dependencies
"""

from __future__ import annotations
import re
import unicodedata
from difflib import SequenceMatcher
from typing import Tuple

from .schemas import CampusTierConfig, CampusTierLevel


# Kamus Akronim & Sinonim Perguruan Tinggi Terkemuka Indonesia
ACRONYM_DICTIONARY: dict[str, str] = {
    # Top Tier & PTN Otonom
    "ui": "universitas indonesia",
    "univ indonesia": "universitas indonesia",
    "itb": "institut teknologi bandung",
    "ugm": "universitas gadjah mada",
    "its": "institut teknologi sepuluh nopember",
    "ipb": "institut pertanian bogor",
    "ipb university": "institut pertanian bogor",
    "unpad": "universitas padjadjaran",
    "undip": "universitas diponegoro",
    "unair": "universitas airlangga",
    "ub": "universitas brawijaya",
    "unibraw": "universitas brawijaya",
    "uns": "universitas sebelas maret",
    "upi": "universitas pendidikan indonesia",
    "usu": "universitas sumatera utara",
    "unhas": "universitas hasanuddin",
    "unand": "universitas andalas",
    "uny": "universitas negeri yogyakarta",
    "unj": "universitas negeri jakarta",
    "unesa": "universitas negeri surabaya",
    "unila": "universitas lampung",
    "unri": "universitas riau",
    "unp": "universitas negeri padang",
    "unsoed": "universitas jenderal soedirman",
    "upn": "universitas pembangunan nasional veteran",
    "upnvj": "universitas pembangunan nasional veteran jakarta",
    "upnyk": "universitas pembangunan nasional veteran yogyakarta",
    "upn veteran": "universitas pembangunan nasional veteran",

    # Perguruan Tinggi Swasta Unggulan
    "binus": "universitas bina nusantara",
    "binus university": "universitas bina nusantara",
    "telkom": "universitas telkom",
    "telkom university": "universitas telkom",
    "tel-u": "universitas telkom",
    "tel u": "universitas telkom",
    "univ telkom": "universitas telkom",
    "trisakti": "universitas trisakti",
    "atmajaya": "universitas katolik indonesia atma jaya",
    "atma jaya": "universitas katolik indonesia atma jaya",
    "unika atma jaya": "universitas katolik indonesia atma jaya",
    "uajy": "universitas atma jaya yogyakarta",
    "parahyangan": "universitas katolik parahyangan",
    "unpar": "universitas katolik parahyangan",
    "tarumanagara": "universitas tarumanagara",
    "untar": "universitas tarumanagara",
    "gunadarma": "universitas gunadarma",
    "gundar": "universitas gunadarma",
    "mercubuana": "universitas mercu buana",
    "mercu buana": "universitas mercu buana",
    "umb": "universitas mercu buana",
    "uai": "universitas al azhar indonesia",
    "umn": "universitas multimedia nusantara",
    "prasetiya mulya": "universitas prasetiya mulya",
    "prasmul": "universitas prasetiya mulya",
    "president university": "president university",
    "presuniv": "president university",

    # Politeknik Negeri
    "polban": "politeknik negeri bandung",
    "pnj": "politeknik negeri jakarta",
    "pens": "politeknik elektronika negeri surabaya",
    "polinema": "politeknik negeri malang",
    "polije": "politeknik negeri jember",
    "polines": "politeknik negeri semarang",

    # UIN / IAIN
    "uin jakarta": "universitas islam negeri syarif hidayatullah jakarta",
    "uin syarif hidayatullah": "universitas islam negeri syarif hidayatullah jakarta",
    "uin suka": "universitas islam negeri sunan kalijaga yogyakarta",
    "uin sunan kalijaga": "universitas islam negeri sunan kalijaga yogyakarta",
}

# Lokasi kampus umum yang sering disematkan pelamar
COMMON_CAMPUS_LOCATIONS = {
    "ganesha", "jatinangor", "depok", "salemba", "dramaga", "bulaksumur",
    "tembalang", "sukolilo", "kentingan", "rawamangun", "karangmalang",
    "bandung", "jakarta", "yogyakarta", "jogja", "surabaya", "semarang",
    "bogor", "medan", "malang", "padang", "makassar", "solo", "surakarta",
    "kampus a", "kampus b", "kampus c", "kampus d", "main campus", "indonesia"
}


def clean_text(raw_text: str) -> str:
    """Normalisasi teks dasar: NFKC unicode, lowercase, dan pembersihan tanda baca."""
    if not raw_text:
        return ""
    normalized = unicodedata.normalize("NFKC", str(raw_text)).lower()
    # Hapus tanda baca dan karakter non-alfanumerik menjadi spasi tunggal
    cleaned = re.sub(r"[^a-z0-9\s]", " ", normalized)
    return " ".join(cleaned.split())


def resolve_canonical_name(text: str) -> str:
    """
    Memetakan akronim atau alias kampus ke bentuk kanonikal standar.
    """
    cleaned = clean_text(text)
    if not cleaned:
        return ""

    # 1. Cek kecocokan langsung kamus akronim
    if cleaned in ACRONYM_DICTIONARY:
        return ACRONYM_DICTIONARY[cleaned]

    # 2. Hapus token lokasi kampus jika ada di akhir (misal: 'itb ganesha' -> 'itb')
    tokens = cleaned.split()
    if len(tokens) > 1 and tokens[-1] in COMMON_CAMPUS_LOCATIONS:
        shortened = " ".join(tokens[:-1])
        if shortened in ACRONYM_DICTIONARY:
            return ACRONYM_DICTIONARY[shortened]

    # 3. Normalisasi awalan singkatan umum
    normalized_tokens = []
    for token in tokens:
        if token in ("univ", "universiti"):
            normalized_tokens.append("universitas")
        elif token in ("inst",):
            normalized_tokens.append("institut")
        elif token in ("poltek",):
            normalized_tokens.append("politeknik")
        else:
            normalized_tokens.append(token)

    normalized_phrase = " ".join(normalized_tokens)
    if normalized_phrase in ACRONYM_DICTIONARY:
        return ACRONYM_DICTIONARY[normalized_phrase]

    return normalized_phrase


def fuzzy_similarity(s1: str, s2: str) -> float:
    """
    Menghitung kesamaan string toleran (SequenceMatcher + Token Sort).
    Mengembalikan rasio kesamaan dalam interval [0.0, 1.0].
    """
    if not s1 or not s2:
        return 0.0
    if s1 == s2:
        return 1.0

    direct_ratio = SequenceMatcher(None, s1, s2).ratio()

    # Token sort ratio untuk toleransi urutan kata
    t1 = " ".join(sorted(s1.split()))
    t2 = " ".join(sorted(s2.split()))
    token_ratio = SequenceMatcher(None, t1, t2).ratio()

    return max(direct_ratio, token_ratio)


def is_campus_matched(candidate_campus: str, target_campus: str) -> bool:
    """
    Mengevaluasi kesamaan semantik antara input kandidat dan target kampus HR.
    """
    clean_cand = clean_text(candidate_campus)
    clean_target = clean_text(target_campus)

    if not clean_cand or not clean_target:
        return False

    canon_cand = resolve_canonical_name(clean_cand)
    canon_target = resolve_canonical_name(clean_target)

    # 1. Kecocokan persis teks kanonikal atau teks bersih
    if canon_cand == canon_target or clean_cand == clean_target:
        return True

    # 2. Relasi substring semantik
    if canon_target in canon_cand or canon_cand in canon_target:
        return True
    if clean_target in clean_cand or clean_cand in clean_target:
        return True

    # 3. Evaluasi kesamaan token kata
    cand_tokens = set(canon_cand.split())
    target_tokens = set(canon_target.split())
    if target_tokens and target_tokens.issubset(cand_tokens):
        return True
    if cand_tokens and cand_tokens.issubset(target_tokens) and len(cand_tokens) >= 2:
        return True

    # 4. Evaluasi kemiripan fuzzy (Ambang batas >= 0.88 sesuai RFC Bab 4.2)
    if fuzzy_similarity(canon_cand, canon_target) >= 0.88:
        return True
    if fuzzy_similarity(clean_cand, clean_target) >= 0.88:
        return True

    return False


def resolve_campus_tier(
    raw_campus_str: str,
    tier_config: CampusTierConfig,
    is_program_vacancy: bool = False
) -> Tuple[CampusTierLevel, int]:
    """
    Algoritma Resolusi Dua Tahap: Resolusi Nama Kanonikal & Klasifikasi Tier Kampus.
    
    Invarian Batas:
    - Jika lowongan bertipe program gabungan atau konfigurasi tier kosong:
      Mengembalikan (CampusTierLevel.NEUTRALIZED, 0).
    - Tier 1: 100 poin
    - Tier 2: 75 poin
    - Tier 3: 50 poin
    - Kampus terakreditasi di luar daftar target (Unlisted): 25 poin
    """
    # 1. Invarian Lowongan Program atau Konfigurasi Tier Kosong
    if is_program_vacancy or tier_config.is_empty():
        return CampusTierLevel.NEUTRALIZED, 0

    if not raw_campus_str or not raw_campus_str.strip():
        return CampusTierLevel.UNLISTED, 25

    # 2. Evaluasi Derajat Keanggotaan Set (Hierarki Tier 1 -> Tier 2 -> Tier 3)
    tier_hierarchy = [
        (CampusTierLevel.TIER_1, tier_config.tier_1_institutions, 100),
        (CampusTierLevel.TIER_2, tier_config.tier_2_institutions, 75),
        (CampusTierLevel.TIER_3, tier_config.tier_3_institutions, 50),
    ]

    for tier_level, target_institutions, score in tier_hierarchy:
        for target in target_institutions:
            if is_campus_matched(raw_campus_str, target):
                return tier_level, score

    # 3. Fallback Kampus Terakreditasi Luar Daftar Target
    return CampusTierLevel.UNLISTED, 25
