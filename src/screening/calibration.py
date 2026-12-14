"""
Kalibrasi skor: membandingkan skor sistem (Jev) dengan penilaian HR.

Dipakai halaman "Penilaian HR" (perbandingan di aplikasi) dan `scripts/calibrate_scores.py`
(perbandingan dari berkas Excel). Hanya menghitung; tidak mengubah batas, rubrik, atau skor.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence, Tuple

# Rule 6.1 (yang sedang dikalibrasi)
TINGGI, SEDANG = 80.0, 50.0
CATEGORIES = ("Tinggi", "Sedang", "Rendah")


def category(score: float, high: float = TINGGI, mid: float = SEDANG) -> str:
    return "Tinggi" if score >= high else ("Sedang" if score >= mid else "Rendah")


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
    if n < 2:
        return None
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


def interview_ranking(yes: Sequence[float], no: Sequence[float]) -> Optional[float]:
    """Peluang skor sistem kandidat 'lanjut wawancara' lebih tinggi daripada yang 'tidak'."""
    if not yes or not no:
        return None
    pairs = sum((y > x) + 0.5 * (y == x) for y in yes for x in no)
    return pairs / (len(yes) * len(no))


def summarize(pairs: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    """Ringkasan untuk pasangan {sistem, hr, kategori_hr, wawancara (bool atau None)}.

    Angka yang butuh paling sedikit 3 pasangan bernilai None bila datanya kurang.
    """
    n = len(pairs)
    s = [float(p["sistem"]) for p in pairs]
    h = [float(p["hr"]) for p in pairs]
    hc = [p["kategori_hr"] for p in pairs]
    sc = [category(x) for x in s]
    out: Dict[str, Any] = {
        "pairs": n,
        "batas_tinggi": TINGGI,
        "batas_sedang": SEDANG,
        "rata_sistem": None,
        "rata_hr": None,
        "selisih_rata": None,
        "selisih_absolut_rata": None,
        "spearman": None,
        "kategori_cocok": sum(a == b for a, b in zip(sc, hc)),
        "tinggi_sistem": sc.count("Tinggi"),
        "tinggi_hr": hc.count("Tinggi"),
        "batas_saran": None,
        "pemetaan_linear": None,
        "peluang_wawancara": None,
    }
    if n:
        out["rata_sistem"] = sum(s) / n
        out["rata_hr"] = sum(h) / n
        diff = [a - b for a, b in zip(s, h)]
        out["selisih_rata"] = sum(diff) / n
        out["selisih_absolut_rata"] = sum(abs(d) for d in diff) / n
    if n < 3:
        return out
    out["spearman"] = spearman(s, h)
    high, mid, hits = best_thresholds(s, hc)
    out["batas_saran"] = {"tinggi": high, "sedang": mid, "cocok": hits}
    fit = linear_fit(s, h)
    if fit:
        a, b = fit
        out["pemetaan_linear"] = {
            "a": a,
            "b": b,
            "setara_hr_tinggi": (TINGGI - b) / a if a > 0 else None,
            "setara_hr_sedang": (SEDANG - b) / a if a > 0 else None,
        }
    yes = [float(p["sistem"]) for p in pairs if p.get("wawancara") is True]
    no = [float(p["sistem"]) for p in pairs if p.get("wawancara") is False]
    out["peluang_wawancara"] = interview_ranking(yes, no)
    out["jumlah_wawancara_ya"] = len(yes)
    out["jumlah_wawancara_tidak"] = len(no)
    return out
