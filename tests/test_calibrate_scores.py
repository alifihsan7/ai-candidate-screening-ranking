"""Tes skrip kalibrasi skor dengan data karangan."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import calibrate_scores as cal  # noqa: E402


def _write(path: Path, text: str) -> Path:
    path.write_text(text, encoding="utf-8")
    return path


def test_rank_correlation_and_linear_fit():
    assert cal.spearman([1, 2, 3, 4], [10, 20, 30, 40]) == 1.0
    assert round(cal.spearman([1, 2, 3, 4], [40, 30, 20, 10]), 6) == -1.0
    a, b = cal.linear_fit([50, 60, 70], [60, 72, 84])
    assert round(a, 6) == 1.2 and round(b, 6) == 0.0


def test_best_threshold_matches_hr_categories():
    # Sistem selalu 10 poin di bawah HR: batas Tinggi yang cocok turun ke sekitar 70
    system = [72, 75, 65, 55, 45, 30]
    hr_cat = ["Tinggi", "Tinggi", "Sedang", "Sedang", "Rendah", "Rendah"]
    high, mid, hits = cal.best_thresholds(system, hr_cat)
    assert hits == 6
    assert 66 <= high <= 72 and 46 <= mid <= 55


def test_report_from_csv_skips_example_row_and_never_prints_names(tmp_path):
    hr = _write(tmp_path / "hr.csv",
                "no_cv,nama,skor_hr,kategori_hr,wawancara\n"
                "CONTOH,Contoh Pelamar,72,Sedang,Ya\n"
                "9001,Budi Contoh,85,Tinggi,Ya\n"
                "9002,Sari Contoh,82,Tinggi,Ya\n"
                "9003,Andi Contoh,60,Sedang,Ragu\n"
                "9004,Rina Contoh,40,Rendah,Tidak\n")
    system = _write(tmp_path / "sys.csv",
                    "no_cv,skor,kategori\n9001,74,Sedang\n9002,73,Sedang\n9003,55,Sedang\n9004,35,Rendah\n9005,60,Sedang\n")
    text = cal.report(cal.read_hr(hr), cal.read_system(system))
    assert "CONTOH" not in text and "Budi" not in text
    assert "Tanpa penilaian HR: 9005" in text
    assert "Pasangan: 4" in text
    assert "Kandidat Tinggi: sistem 0, HR 2" in text
    assert "Korelasi urutan (Spearman): 1.00" in text
    assert "100% (2 Ya, 1 Tidak)" in text


def test_too_few_pairs_is_reported(tmp_path):
    hr = _write(tmp_path / "hr.csv", "no_cv,skor_hr\n9001,80\n")
    system = _write(tmp_path / "sys.csv", "no_cv,skor\n9001,70\n")
    assert "butuh paling sedikit 3" in cal.report(cal.read_hr(hr), cal.read_system(system))
