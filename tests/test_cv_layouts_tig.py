"""Pola CV dari temuan uji TIG (20 November 2026), ditulis ulang dengan data sintetis.

Pembaca kode dipakai saat Gemini gagal; pola ini dulu menghasilkan nama perusahaan di kolom
jabatan, kalimat uraian sebagai jabatan, keahlian terpecah tanda kurung, dan lokasi di nama perusahaan.
"""

from __future__ import annotations

from datetime import date

from src.ingestion.cv_parser import (
    parse_experiences,
    parse_skill_items,
    split_sections,
    split_skill_list,
    split_title_company,
    strip_company_location,
)
from src.ingestion.extractor import parse_cv_text_to_draft_form

TODAY = date(2026, 12, 1)


def _jobs(text: str):
    return [(e.job_title, e.company_name, e.duration_months) for e in parse_experiences(text, TODAY)]


def test_title_and_company_on_one_line_without_separator():
    assert split_title_company("Full Stack Developer Sinar Finansial Sintetis") == (
        "Full Stack Developer",
        "Sinar Finansial Sintetis",
    )
    assert split_title_company("Laboratory Assistant Universitas Contoh") == ("Laboratory Assistant", "Universitas Contoh")
    # Bukan nama perusahaan: kata jabatan lain, kota, atau huruf kecil
    assert split_title_company("Backend Developer Intern") == ("Backend Developer Intern", "")
    assert split_title_company("Frontend Developer Bandung") == ("Frontend Developer Bandung", "")
    assert split_title_company("Head of Engineering") == ("Head of Engineering", "")


def test_pt_abbreviation_dot_is_not_a_sentence_end():
    text = "Software Developer PT. Contoh Digital Sintetis\nMar 2021 - Feb 2023 Makassar\nMembangun situs."
    assert _jobs(text)[0][:2] == ("Software Developer", "PT. Contoh Digital Sintetis")


def test_company_line_above_title_line_and_bulleted_date():
    text = (
        "Studio Sintetis\n"
        "Junior Programmer Juli 2022 - Oktober 2022\n"
        "- Memperbaiki bug\n"
        "PT CONTOH SOLUSI INFORMATIKA\n"
        "Frontend Developer\n"
        "- Mei 2023 - November 2024\n"
        "- Membuat aplikasi web\n"
    )
    assert _jobs(text) == [
        ("Junior Programmer", "Studio Sintetis", 4),
        ("Frontend Developer", "PT Contoh Solusi Informatika", 19),
    ]


def test_title_company_pairs_when_dates_sit_in_another_column():
    # Tanggal terkumpul di bawah (kolom samping); tidak dipasangkan dengan tebakan
    text = (
        "Lead Backend Developer\n"
        "PT. Contoh Logika Sintetis\n"
        "- Merancang API untuk layanan publik.\n"
        "Senior Staff MIS Programmer\n"
        "PT Contoh Saksama, Jakarta\n"
        "- Mengembangkan aplikasi internal.\n"
        "Februari 2022 - Mei 2023\n"
        "Januari 2023 - Juli 2024\n"
    )
    jobs = _jobs(text)
    assert [j[:2] for j in jobs] == [
        ("Lead Backend Developer", "PT. Contoh Logika Sintetis"),
        ("Senior Staff MIS Programmer", "PT Contoh Saksama"),
    ]
    assert jobs[1][2] is None


def test_company_and_city_before_date_then_title_below():
    text = (
        "Contoh Pte Ltd - Singapore Jul 2024 - Aug 2024\n"
        "Full Stack Developer (Freelance)\n"
        "- Membangun LMS.\n"
    )
    assert _jobs(text)[0][:2] == ("Full Stack Developer (Freelance)", "Contoh Pte Ltd")


def test_jobs_listed_under_skills_heading_move_to_experience():
    text = (
        "## SKILLS\n\nNodeJs, VueJS, MySQL\n\n## Studio Sintetis\n\n"
        "Junior Programmer Juli 2022 - Oktober 2022\n\n- Fixes & Bugs\n- Add new feature\n"
    )
    sections = split_sections(text)
    assert "Fixes & Bugs" not in sections["skills"]
    assert "Junior Programmer" in sections["experience"]
    draft = parse_cv_text_to_draft_form(text)
    assert "Fixes & Bugs" not in draft["skills"]
    assert draft["experiences"][0]["company_name"] == "Studio Sintetis"


def test_dated_training_under_skills_is_not_moved_to_experience():
    text = "## SKILLS\n\nGolang, Docker\nAWS re/start, Orbit Academy Sintetis\nJanuari 2022 - Maret 2022\n"
    assert "experience" not in split_sections(text)


def test_skill_list_split_respects_parentheses():
    assert split_skill_list("PHP (Laravel, CodeIgniter, Yii), Ruby on Rails, Java (Spring, Play)") == [
        "PHP", "Laravel", "CodeIgniter", "Yii", "Ruby on Rails", "Java", "Spring", "Play",
    ]
    assert split_skill_list("GIT(Github, Gitlab), CI/CD pipelines(GitHub Actions), Docker") == [
        "GIT", "Github", "Gitlab", "CI/CD pipelines", "GitHub Actions", "Docker",
    ]
    assert split_skill_list("UI/UX Design, Swagger/OpenAPI") == ["UI/UX Design", "Swagger", "OpenAPI"]
    # Baris terpotong: kurung tidak berpasangan tetap memisah
    assert split_skill_list("PHP (Laravel, CI") == ["PHP", "Laravel", "CI"]
    # Tingkat kemahiran dan keterangan dalam kurung bukan keahlian
    assert split_skill_list("English (Fluent), Jira (untuk manajemen tugas)") == ["English", "Jira"]


def test_skill_items_drop_company_years_and_handles():
    section = "PT Contoh Sintetis (VTECH) 2020 - 2021 Yogyakarta, Indonesia\n- https://github.com/budisintetis Website, Python"
    items = parse_skill_items(section, exclude={"budisintetis"})
    assert "Python" in items
    assert not any("2020" in i or i.startswith("PT ") or i == "Indonesia" or "budisintetis" in i for i in items)


def test_location_is_stripped_from_company_name():
    assert strip_company_location("Contoh Pte Ltd - Singapore") == "Contoh Pte Ltd"
    assert strip_company_location("PT Contoh l Bandung") == "PT Contoh"
    assert strip_company_location("PT. Contoh Sintetis| Bandung") == "PT. Contoh Sintetis"
    assert strip_company_location("PT Contoh - Jakarta, Indonesia.") == "PT Contoh"
    assert strip_company_location("PT Contoh Indonesia, Jakarta") == "PT Contoh Indonesia"
    # Hanya lokasi: bukan nama perusahaan, dikosongkan (G-02)
    assert strip_company_location("Remote") == ""
    assert strip_company_location("Bandung") == ""
    # Nama yang memuat kata tempat tanpa pemisah tetap utuh
    assert strip_company_location("Telkom Indonesia") == "Telkom Indonesia"
    assert strip_company_location("PT Bank Jakarta") == "PT Bank Jakarta"


def test_city_after_company_is_not_part_of_the_title():
    assert split_title_company("PT CONTOH SOLUSI | Bandung Software Engineer") == ("Software Engineer", "PT Contoh Solusi")
    assert split_title_company("PT Contoh | Bandung Raya") == ("Bandung Raya", "PT Contoh")
