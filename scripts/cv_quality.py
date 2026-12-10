"""
Ukuran mutu isian hasil ekstraksi CV untuk umpan balik TIG (Desember 2026).

Sengaja dibuat terpisah dan lebih sederhana dari pengaman di `src/ingestion/llm_extractor.py`,
supaya angka di laporan tidak hanya mengulang aturan yang sedang diuji.

- jabatan_berisi_pt: jabatan memuat penanda perusahaan (PT, CV, Tbk, Inc, Ltd, ...), pemisah tempat
  kerja ("at", "di", "@"), atau nama perusahaan entri itu sendiri.
- pt_berisi_jabatan: nama perusahaan berupa nama posisi (ada kata jabatan, tanpa penanda perusahaan).
- skill_kalimat: lebih dari 4 kata, diakhiri titik, atau berisi titik koma.
- skill_kurung: tanda kurung tidak berpasangan (hasil pecahan "PHP (Laravel" dan "Yii)").
- skill_dari_uraian: keahlian 3 kata atau lebih yang tersalin dari uraian pekerjaan.
- tautan: jumlah tautan profil/portofolio yang terbaca.

`quality()` hanya mengembalikan angka. `examples()` mengembalikan nilai yang bermasalah untuk
ditinjau manusia; simpan hanya di cv_uji/ (data pribadi, tidak di-commit), jangan dicetak.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List

COMPANY_WORD = re.compile(r"(?i)\b(?:pt|cv|tbk|inc|ltd|llc|corp|persero|company)\b\.?")
# "|" tidak dihitung: sering memisahkan dua jabatan ("Backend | Full stack Developer")
WORKPLACE_JOINT = re.compile(r"(?i)\s(?:at|di)\s|\s@\s?")
TITLE_WORD = re.compile(
    r"(?i)\b(?:developer|engineer|analyst|manager|designer|intern|staff|programmer|consultant|specialist|"
    r"officer|administrator|admin|scientist|magang|assistant|asisten|supervisor|coordinator|koordinator)\b"
)


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^\w]+", " ", (text or "").casefold())).strip()


def title_has_company(exp: Dict[str, Any]) -> bool:
    title = exp.get("job_title") or ""
    if not title:
        return False
    if COMPANY_WORD.search(title) or WORKPLACE_JOINT.search(title):
        return True
    company = _norm(exp.get("company_name") or "")
    return len(company) >= 3 and f" {company} " in f" {_norm(title)} "


def company_is_title(exp: Dict[str, Any]) -> bool:
    company = exp.get("company_name") or ""
    return bool(company) and bool(TITLE_WORD.search(company)) and not COMPANY_WORD.search(company)


def skill_is_sentence(skill: str) -> bool:
    return len(skill.split()) > 4 or skill.rstrip().endswith(".") or ";" in skill


def skill_broken_paren(skill: str) -> bool:
    return skill.count("(") != skill.count(")")


def skill_from_description(skill: str, descriptions: List[str]) -> bool:
    n = _norm(skill)
    return len(n.split()) >= 3 and any(f" {n} " in f" {d} " for d in descriptions)


def _links(draft: Dict[str, Any]) -> List[str]:
    links = draft.get("social_media_links")
    if links is None:
        links = (draft.get("personal_info") or {}).get("social_media_links")
    return [x for x in links or [] if x]


def _parts(draft: Dict[str, Any]):
    exps = draft.get("experiences") or []
    skills = [s for s in draft.get("skills") or [] if isinstance(s, str)]
    descs = [_norm(e.get("job_scope_description") or "") for e in exps]
    return exps, skills, descs


def quality(draft: Dict[str, Any]) -> Dict[str, int]:
    exps, skills, descs = _parts(draft)
    return {
        "jabatan_berisi_pt": sum(1 for e in exps if title_has_company(e)),
        "pt_berisi_jabatan": sum(1 for e in exps if company_is_title(e)),
        "skill_kalimat": sum(1 for s in skills if skill_is_sentence(s)),
        "skill_kurung": sum(1 for s in skills if skill_broken_paren(s)),
        "skill_dari_uraian": sum(1 for s in skills if skill_from_description(s, descs)),
        "tautan": len(_links(draft)),
    }


def examples(draft: Dict[str, Any]) -> Dict[str, List[Any]]:
    exps, skills, descs = _parts(draft)
    return {
        "jabatan_berisi_pt": [[e.get("company_name"), e.get("job_title")] for e in exps if title_has_company(e)],
        "pt_berisi_jabatan": [[e.get("company_name"), e.get("job_title")] for e in exps if company_is_title(e)],
        "skill_kalimat": [s for s in skills if skill_is_sentence(s)],
        "skill_kurung": [s for s in skills if skill_broken_paren(s)],
        "skill_dari_uraian": [s for s in skills if skill_from_description(s, descs)],
    }
