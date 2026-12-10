"""
Membandingkan hasil pembaca kode dengan Gemini pada CV di cv_uji/ (data pribadi, tidak di-commit).

PERHATIAN: skrip ini MENGIRIM teks CV ke layanan AI (penyedia di LLM_BASE_URL),
persis seperti production: hanya teks yang sudah lewat `build_cv_text_state` (tanpa nama,
kontak, alamat, usia, dan baris data terlarang). Aturan proyek: uji ke layanan luar hanya
dengan data sintetis; jalankan dengan CV asli hanya atas keputusan pemilik produk.

    .venv/bin/python scripts/cv_eval_ai.py

Butuh cache teks dari scripts/cv_eval.py. Laporan hanya angka; isi CV tidak dicetak.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import sys
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def load_env() -> None:
    """Membaca .env tanpa mencetak isinya (layanan production memakai berkas yang sama)."""
    env = ROOT / ".env"
    if not env.exists():
        return
    for line in env.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, _, value = line.partition("=")
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


load_env()

sys.path.insert(0, str(ROOT / "scripts"))
from cv_quality import examples, quality  # noqa: E402
from src.ingestion.cv_parser import split_sections  # noqa: E402
from src.ingestion.extractor import parse_cv_text_to_draft_form  # noqa: E402
from src.ingestion.llm_extractor import EXTRACT_BREAKER, extract_with_genai, extractor_settings  # noqa: E402

FOLDER = ROOT / "cv_uji"


class Capture(logging.Handler):
    """Menangkap angka log ekstraksi (detik, bagian, terisi, dibuang); isi CV tidak ada di log."""

    def __init__(self) -> None:
        super().__init__()
        self.last: Dict[str, Any] = {}

    def emit(self, record: logging.LogRecord) -> None:
        if record.getMessage().startswith("Ekstraksi CV AI generatif") and isinstance(record.args, tuple):
            if len(record.args) == 4:
                self.last = {"detik": round(record.args[0], 1), "dibuang": record.args[3]}
            else:
                self.last = {"gagal": record.getMessage()[:80]}


def summary(draft: Dict[str, Any]) -> Dict[str, Any]:
    edus = draft["educations"]
    exps = draft["experiences"]
    return {
        "edu_lengkap": sum(1 for e in edus if e["institution_name"] and e["degree_level"] and e["graduation_year"]),
        "edu": len(edus),
        "exp": len(exps),
        "exp_tanpa_pt": sum(1 for e in exps if not e["company_name"]),
        "exp_tanpa_durasi": sum(1 for e in exps if not e["duration_months"]),
        "exp_beruraian": sum(1 for e in exps if len(e.get("job_scope_description") or "") >= 20),
        "proyek": len(draft.get("portfolios") or []),
        "keahlian": len(draft.get("skills") or []),
        "bahasa": len(draft.get("languages") or []),
        **quality(draft),
    }


def result_view(draft: Dict[str, Any]) -> Dict[str, Any]:
    """Isian yang dinilai TIG, untuk dicocokkan dengan kunci jawaban (tanpa kontak dan nama)."""
    return {
        "pengalaman": [[e["company_name"], e["job_title"], e["duration_months"]] for e in draft["experiences"]],
        "keahlian": list(draft.get("skills") or []),
        "tautan": len(draft.get("social_media_links") or []),
        "oleh": draft.get("_extracted_by") or "kode",
    }


async def main() -> None:
    settings = extractor_settings()
    if settings is None:
        sys.exit("Penyedia AI tidak dikonfigurasi (LLM_BASE_URL/LLM_MODEL).")
    capture = Capture()
    logging.getLogger("src.ingestion.llm_extractor").addHandler(capture)
    logging.getLogger("src.ingestion.llm_extractor").setLevel(logging.INFO)

    rows: List[Dict[str, Any]] = []
    details: Dict[str, Any] = {}
    label = os.environ.get("LAPORAN_LABEL", "").strip()
    for cached in sorted((FOLDER / ".teks").glob("*.json")):
        text = json.loads(cached.read_text())["text"]
        code = parse_cv_text_to_draft_form(text)
        EXTRACT_BREAKER.reset()  # satu kegagalan tidak boleh melewati CV berikutnya
        capture.last = {}
        ai = await extract_with_genai(split_sections(text), json.loads(json.dumps(code)), settings)
        rows.append({
            "id": cached.stem,
            "kode": summary(code),
            "ai": summary(ai),
            "pakai_ai": ai.get("_extracted_by") == "genai",
            **capture.last,
        })
        # Nilai yang bermasalah untuk ditinjau manusia: hanya disimpan di cv_uji/, tidak dicetak
        details[cached.stem] = {"kode": examples(code), "ai": examples(ai), "hasil_ai": result_view(ai)}
        print(f"selesai {cached.stem}", file=sys.stderr, flush=True)
    suffix = f"_{label}" if label else ""
    (FOLDER / f".laporan_ai{suffix}.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1))
    (FOLDER / f".contoh_masalah{suffix}.json").write_text(json.dumps(details, ensure_ascii=False, indent=1))

    cols = ["edu_lengkap", "exp", "exp_tanpa_pt", "exp_beruraian", "proyek", "keahlian", "bahasa",
            "jabatan_berisi_pt", "pt_berisi_jabatan", "skill_kalimat", "skill_kurung", "skill_dari_uraian", "tautan"]
    print(f"{'id':<5} {'dtk':>5}  " + "  ".join(f"{c:>13}" for c in cols) + "  dibuang (tidak ada di CV)")
    print(f"{'':<5} {'':>5}  " + "  ".join(f"{'kode→AI':>13}" for _ in cols))
    for r in rows:
        if "gagal" in r or not r["pakai_ai"]:
            print(f"{r['id']:<5} AI GAGAL/DILEWATI {r.get('gagal', '')}")
            continue
        cells = "  ".join(f"{str(r['kode'][c]) + '→' + str(r['ai'][c]):>13}" for c in cols)
        print(f"{r['id']:<5} {r.get('detik', ''):>5}  {cells}  {r.get('dibuang') or '-'}")
    total = {c: (sum(r["kode"][c] for r in rows), sum(r["ai"][c] for r in rows)) for c in cols}
    print("TOTAL " + "  ".join(f"{c}: {k}→{a}" for c, (k, a) in total.items()))


if __name__ == "__main__":
    asyncio.run(main())
