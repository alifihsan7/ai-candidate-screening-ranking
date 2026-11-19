"""
Uji lokal pembacaan CV pada folder cv_uji/ (di-ignore git, berisi data pribadi).

Tidak memanggil Gemini, Jev, atau jaringan apa pun. Laporan hanya berisi angka
dan jenis masalah per nomor CV; isi CV tidak dicetak.

    .venv/bin/python scripts/cv_eval.py            # baca PDF (pakai cache teks bila ada)
    .venv/bin/python scripts/cv_eval.py --baca-ulang

Teks hasil Docling disimpan di cv_uji/.teks/ agar putaran berikutnya cepat.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.ingestion.cv_parser import split_sections  # noqa: E402
from src.ingestion.extractor import parse_cv_text_to_draft_form  # noqa: E402
from src.ingestion.llm_extractor import SECTION_MAP  # noqa: E402
from src.screening.pii_gate import (  # noqa: E402
    _ADDRESS_LINE,
    _AGE_PHRASE,
    _PERSONAL_WORD_LINE,
    _FULL_DATE,
    PiiLeakError,
    build_cv_text_state,
    find_contact_patterns,
)

FOLDER = ROOT / "cv_uji"
CACHE = FOLDER / ".teks"
YEAR = re.compile(r"\b(?:19|20)\d{2}\b")


def cv_id(path: Path) -> str:
    match = re.match(r"(\d+)", path.name)
    return match.group(1) if match else path.stem[:8]


def read_text(path: Path, reread: bool) -> Dict[str, Any]:
    CACHE.mkdir(exist_ok=True)
    cached = CACHE / f"{cv_id(path)}.json"
    if cached.exists() and not reread:
        return json.loads(cached.read_text())
    from src.ingestion.document_reader import read_document

    started = time.monotonic()
    result = read_document(path.read_bytes(), path.name)
    info = {"text": result.text, "method": result.method, "ocr": result.used_ocr,
            "detik": round(time.monotonic() - started, 1)}
    cached.write_text(json.dumps(info, ensure_ascii=False))
    return info


def true_name_terms(path: Path) -> List[str]:
    """Nama pelamar dari nama berkas ("3531_Nama Lengkap_..."), hanya untuk kunci jawaban lokal."""
    parts = path.name.split("_")
    return [w for w in parts[1].split() if len(w) >= 3] if len(parts) > 2 else []


def words(text: str) -> int:
    return len(re.findall(r"\w+", text or ""))


def gemini_input(sections: Dict[str, str], name_terms: List[str]) -> Dict[str, Any]:
    """Berapa banyak teks CV yang sampai ke Gemini: mode bagian (sekarang) vs seluruh teks tersaring."""
    targeted = {SECTION_MAP[k]: v for k, v in sections.items() if k in SECTION_MAP}
    rest = "\n".join(v for k, v in sections.items() if k not in SECTION_MAP and k != "contact")
    combined = {**targeted, "teks_cv": rest} if rest.strip() else dict(targeted)
    out: Dict[str, Any] = {}
    for mode, parts in (("bagian", targeted), ("seluruh", combined)):
        try:
            state = build_cv_text_state(parts, remove_terms=name_terms) if parts else None
            text = "\n".join(state.data.values()) if state else ""
            out[mode] = {"kata": words(text), "lolos": True, "text": text}
        except PiiLeakError as exc:
            out[mode] = {"kata": 0, "lolos": False, "galat": str(exc)[:80], "text": ""}
    return out


def leak_checks(text: str, name_terms: List[str], email: str, phone: str, true_terms: List[str]) -> List[str]:
    """Sisa data pribadi pada teks yang akan dikirim (mode seluruh teks)."""
    leaks = []
    if find_contact_patterns(text):
        leaks.append("pola kontak")
    if email and email.lower() in text.lower():
        leaks.append("email")
    digits = re.sub(r"\D", "", phone or "")
    if len(digits) >= 8 and digits[-8:] in re.sub(r"\D", "", text):
        leaks.append("nomor HP")
    if any(re.search(rf"\b{re.escape(t)}\b", text, re.IGNORECASE) for t in {*name_terms, *true_terms} if len(t) >= 3):
        leaks.append("nama")
    if any(_ADDRESS_LINE.search(ln) for ln in text.splitlines()):
        leaks.append("alamat")
    if _FULL_DATE.search(text):
        leaks.append("tanggal lengkap")
    if _AGE_PHRASE.search(text) or re.search(r"(?i)\b\d{1,2}\s*[-–—]?\s*years?\s*[-–—]?\s*old\b", text):
        leaks.append("usia")
    if any(_PERSONAL_WORD_LINE.match(ln) for ln in text.splitlines()):
        leaks.append("jenis kelamin/agama/status")
    return leaks


def analyse(path: Path, reread: bool) -> Dict[str, Any]:
    info = read_text(path, reread)
    text = info["text"]
    sections = split_sections(text)
    draft = parse_cv_text_to_draft_form(text)
    name_terms = (draft.get("full_name") or "").split()

    flags: List[str] = []
    name_words = len(name_terms)
    edus = draft["educations"]
    edu_complete = sum(1 for e in edus if e["institution_name"] and e["degree_level"] and e["graduation_year"])
    if not edu_complete:
        flags.append("pendidikan tidak lengkap")
    exps = draft["experiences"]
    odd_titles = sum(1 for e in exps if len(e["job_title"]) > 60 or YEAR.search(e["job_title"]))
    no_company = sum(1 for e in exps if not e["company_name"])
    no_duration = sum(1 for e in exps if e["duration_months"] in (None, 0))
    if not exps:
        flags.append("pengalaman 0")
    if odd_titles:
        flags.append(f"jabatan janggal x{odd_titles}")
    skills = draft["skills"]
    odd_skills = sum(1 for s in skills if len(s.split()) > 5 or _ADDRESS_LINE.search(s))
    if odd_skills:
        flags.append(f"keahlian janggal x{odd_skills}")
    for key in ("experience", "education", "skills"):
        if key not in sections:
            flags.append(f"bagian '{key}' tak dikenali")

    gem = gemini_input(sections, name_terms)
    total = words(text)
    truth = true_name_terms(path)
    contact = (draft.get("email_address", ""), draft.get("phone_number", ""))
    leaks_all = leak_checks(gem["seluruh"]["text"], name_terms, *contact, truth)
    leaks_sec = leak_checks(gem["bagian"]["text"], name_terms, *contact, truth)
    found = {w.lower() for w in name_terms}
    in_text = [w for w in truth if re.search(rf"\b{re.escape(w)}\b", text, re.IGNORECASE)]
    if not in_text:
        name_status = "tak ada di teks"
    elif all(w.lower() in found for w in in_text):
        name_status = "benar"
    elif found & {w.lower() for w in in_text}:
        name_status = "sebagian"
    else:
        name_status = "salah/kosong"
    return {
        "id": cv_id(path),
        "baca": info["method"] + (" (OCR)" if info["ocr"] else ""),
        "detik": info["detik"],
        "kata": total,
        "bagian": sorted(sections),
        "nama_kata": name_words,
        "nama": name_status,
        "email": bool(draft.get("email_address")),
        "hp": bool(draft.get("phone_number")),
        "domisili": bool(draft["preference"].get("current_domicile")),
        "pendidikan": f"{edu_complete}/{len(edus)}",
        "pengalaman": len(exps),
        "tanpa_perusahaan": no_company,
        "tanpa_durasi": no_duration,
        "keahlian": len(skills),
        "ke_gemini_bagian_%": round(100 * gem["bagian"]["kata"] / total) if total else 0,
        "ke_gemini_seluruh_%": round(100 * gem["seluruh"]["kata"] / total) if total else 0,
        "gerbang_seluruh": "lolos" if gem["seluruh"]["lolos"] else gem["seluruh"].get("galat", "gagal"),
        "sisa_data_pribadi": leaks_all,
        "sisa_data_pribadi_bagian": leaks_sec,
        "masalah": flags,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--baca-ulang", action="store_true", help="abaikan cache teks dan baca ulang PDF")
    args = parser.parse_args()
    files = sorted(p for p in FOLDER.iterdir() if p.is_file() and p.suffix.lower() in (".pdf", ".docx"))
    rows = []
    for path in files:  # noqa: B007
        try:
            rows.append(analyse(path, args.baca_ulang))
        except Exception as exc:  # noqa: BLE001
            rows.append({"id": cv_id(path), "galat": type(exc).__name__})
    (FOLDER / ".laporan.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1))

    head = f"{'id':<5} {'baca':<18} {'dtk':>5} {'kata':>5} {'nama':<14} {'edu':>4} {'exp':>3} {'-pt':>3} {'-dur':>4} {'skill':>5} {'bag%':>4} {'all%':>4}  masalah | bocor: mode bagian / mode seluruh"
    print(head)
    print("-" * len(head))
    for r in rows:
        if "galat" in r:
            print(f"{r['id']:<5} GALAT {r['galat']}")
            continue
        print(
            f"{r['id']:<5} {r['baca']:<18} {r['detik']:>5} {r['kata']:>5} {r['nama']:<14} {r['pendidikan']:>4} "
            f"{r['pengalaman']:>3} {r['tanpa_perusahaan']:>3} {r['tanpa_durasi']:>4} {r['keahlian']:>5} "
            f"{r['ke_gemini_bagian_%']:>4} {r['ke_gemini_seluruh_%']:>4}  {', '.join(r['masalah']) or '-'} | "
            f"{', '.join(r['sisa_data_pribadi_bagian']) or '-'} / {', '.join(r['sisa_data_pribadi']) or '-'}"
        )


if __name__ == "__main__":
    main()
