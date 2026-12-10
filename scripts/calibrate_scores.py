"""
Kalibrasi skor: membandingkan skor sistem (Jev) dengan penilaian manual HR TIG.

Pemakaian:
    python scripts/calibrate_scores.py penilaian_hr.xlsx skor_sistem.csv

- penilaian_hr: templat Excel "Penilaian HR" (sheet "Penilaian"), atau CSV berkolom
  no_cv, skor_hr, kategori_hr, wawancara. Baris "CONTOH" dilewati.
- skor_sistem: CSV berkolom no_cv, skor, kategori (kolom lain diabaikan).

Hanya membaca kedua berkas dan mencetak angka; tidak menyentuh database dan tidak mengubah skor.
Nama pelamar tidak dicetak. Berkas masukan berisi data pelamar: simpan di luar repo.
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

# Rule 6.1 (yang sedang dikalibrasi)
TINGGI, SEDANG = 80.0, 50.0


def category(score: float, high: float = TINGGI, mid: float = SEDANG) -> str:
    return "Tinggi" if score >= high else ("Sedang" if score >= mid else "Rendah")


def _num(value) -> Optional[float]:
    if value is None or str(value).strip() == "":
        return None
    try:
        return float(str(value).replace(",", "."))
    except ValueError:
        return None


def _key(value) -> str:
    return str(value or "").strip().split(".")[0]


def read_hr(path: Path) -> Dict[str, dict]:
    rows: List[dict] = []
    if path.suffix.lower() in (".xlsx", ".xlsm"):
        from openpyxl import load_workbook

        sheet = load_workbook(path, data_only=True)["Penilaian"]
        header_row = None
        for r in range(1, 10):
            values = [str(c.value or "").strip() for c in sheet[r]]
            if "No. CV" in values:
                header_row, header = r, values
                break
        if header_row is None:
            sys.exit("Sheet Penilaian tidak punya kolom 'No. CV'.")
        col = {name: i for i, name in enumerate(header)}
        need = {"No. CV": "no_cv", "Skor akhir HR (0–100)": "skor_hr", "Kategori HR": "kategori_hr",
                "Lanjut wawancara?": "wawancara"}
        for cells in sheet.iter_rows(min_row=header_row + 1, values_only=True):
            rows.append({dst: cells[col[src]] if src in col else None for src, dst in need.items()})
    else:
        with path.open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
    out = {}
    for r in rows:
        key = _key(r.get("no_cv"))
        score = _num(r.get("skor_hr"))
        if not key or key.upper() == "CONTOH" or score is None:
            continue
        out[key] = {"skor": score, "kategori": str(r.get("kategori_hr") or "").strip() or category(score),
                    "wawancara": str(r.get("wawancara") or "").strip()}
    return out


def read_system(path: Path) -> Dict[str, dict]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        out = {}
        for r in csv.DictReader(f):
            key, score = _key(r.get("no_cv")), _num(r.get("skor"))
            if key and score is not None:
                out[key] = {"skor": score, "kategori": (r.get("kategori") or "").strip() or category(score)}
    return out


def _ranks(values: List[float]) -> List[float]:
    order = sorted(range(len(values)), key=lambda i: values[i])
    ranks = [0.0] * len(values)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and values[order[j + 1]] == values[order[i]]:
            j += 1
        for k in range(i, j + 1):
            ranks[order[k]] = (i + j) / 2 + 1
        i = j + 1
    return ranks


def _pearson(x: List[float], y: List[float]) -> Optional[float]:
    n = len(x)
    if n < 3:
        return None
    mx, my = sum(x) / n, sum(y) / n
    sxy = sum((a - mx) * (b - my) for a, b in zip(x, y))
    sxx = sum((a - mx) ** 2 for a in x)
    syy = sum((b - my) ** 2 for b in y)
    return sxy / (sxx * syy) ** 0.5 if sxx and syy else None


def spearman(x: List[float], y: List[float]) -> Optional[float]:
    return _pearson(_ranks(x), _ranks(y))


def linear_fit(x: List[float], y: List[float]) -> Optional[Tuple[float, float]]:
    """y ≈ a*x + b (kuadrat terkecil): cara mengubah skor sistem ke skala HR."""
    n = len(x)
    mx, my = sum(x) / n, sum(y) / n
    sxx = sum((a - mx) ** 2 for a in x)
    if not sxx:
        return None
    a = sum((p - mx) * (q - my) for p, q in zip(x, y)) / sxx
    return a, my - a * mx


def best_thresholds(sys_scores: List[float], hr_cats: List[str]) -> Tuple[float, float, int]:
    """Batas Tinggi dan Sedang (pada skor sistem) yang paling banyak cocok dengan kategori HR."""
    best = (TINGGI, SEDANG, -1)
    for high in range(40, 101):
        for mid in range(20, high):
            hits = sum(category(s, high, mid) == c for s, c in zip(sys_scores, hr_cats))
            # Seri: pilih yang paling dekat dengan batas Rule supaya perubahan sekecil mungkin
            if hits > best[2] or (hits == best[2] and abs(high - TINGGI) + abs(mid - SEDANG)
                                  < abs(best[0] - TINGGI) + abs(best[1] - SEDANG)):
                best = (float(high), float(mid), hits)
    return best


def report(hr: Dict[str, dict], system: Dict[str, dict]) -> str:
    keys = sorted(set(hr) & set(system))
    lines = []
    missing_hr, missing_sys = sorted(set(system) - set(hr)), sorted(set(hr) - set(system))
    if missing_hr:
        lines.append(f"Tanpa penilaian HR: {', '.join(missing_hr)}")
    if missing_sys:
        lines.append(f"Tanpa skor sistem: {', '.join(missing_sys)}")
    n = len(keys)
    if n < 3:
        lines.append(f"Pasangan data hanya {n}; butuh paling sedikit 3.")
        return "\n".join(lines)

    s = [system[k]["skor"] for k in keys]
    h = [hr[k]["skor"] for k in keys]
    hc = [hr[k]["kategori"] for k in keys]
    sc = [category(x) for x in s]

    lines.append(f"{'No. CV':<8}{'Sistem':>8}{'HR':>8}{'Selisih':>9}  {'Kategori sistem':<16}{'Kategori HR':<12}Wawancara")
    for k, a, b, ca, cb in zip(keys, s, h, sc, hc):
        mark = "" if ca == cb else "  ≠"
        lines.append(f"{k:<8}{a:>8.1f}{b:>8.1f}{a - b:>+9.1f}  {ca:<16}{cb:<12}{hr[k]['wawancara'] or '-'}{mark}")

    diff = [a - b for a, b in zip(s, h)]
    lines += [
        "",
        f"Pasangan: {n}",
        f"Rata-rata skor sistem {sum(s) / n:.1f}, HR {sum(h) / n:.1f}; selisih rata-rata {sum(diff) / n:+.1f} "
        f"(negatif = sistem lebih rendah dari HR), selisih absolut rata-rata {sum(abs(d) for d in diff) / n:.1f}",
    ]
    rho = spearman(s, h)
    lines.append(f"Korelasi urutan (Spearman): {rho:.2f}" if rho is not None else "Korelasi urutan: tidak bisa dihitung")
    agree = sum(a == b for a, b in zip(sc, hc))
    lines.append(f"Kategori cocok dengan batas sekarang (Tinggi ≥ {TINGGI:.0f}, Sedang ≥ {SEDANG:.0f}): {agree}/{n}")
    lines.append(f"Kandidat Tinggi: sistem {sc.count('Tinggi')}, HR {hc.count('Tinggi')}")

    high, mid, hits = best_thresholds(s, hc)
    lines.append(f"Batas yang paling cocok dengan kategori HR: Tinggi ≥ {high:.0f}, Sedang ≥ {mid:.0f} ({hits}/{n} cocok)")
    fit = linear_fit(s, h)
    if fit:
        a, b = fit
        lines.append(f"Pemetaan linear skor sistem ke skala HR: HR ≈ {a:.2f} × sistem {b:+.1f}")
        if a > 0:
            lines.append(f"  Setara batas HR 80 pada skor sistem: {(TINGGI - b) / a:.1f}; batas HR 50: {(SEDANG - b) / a:.1f}")

    yes = [system[k]["skor"] for k in keys if hr[k]["wawancara"].lower() == "ya"]
    no = [system[k]["skor"] for k in keys if hr[k]["wawancara"].lower() == "tidak"]
    if yes and no:
        pairs = sum((y > x) + 0.5 * (y == x) for y in yes for x in no)
        lines.append(f"Peluang sistem memberi skor lebih tinggi ke kandidat 'Ya wawancara' daripada 'Tidak': "
                     f"{pairs / (len(yes) * len(no)):.0%} ({len(yes)} Ya, {len(no)} Tidak)")
    lines += ["", "Angka ini bahan keputusan pemilik; skrip tidak mengubah batas, rubrik, atau skor yang tersimpan."]
    return "\n".join(lines)


def main() -> None:
    if len(sys.argv) != 3:
        sys.exit("Pemakaian: python scripts/calibrate_scores.py penilaian_hr.(xlsx|csv) skor_sistem.csv")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # konsol Windows bawaannya cp1252 (tanda ≥, ≠, ×)
    print(report(read_hr(Path(sys.argv[1])), read_system(Path(sys.argv[2]))))


if __name__ == "__main__":
    main()
