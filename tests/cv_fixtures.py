"""
CV sintetis untuk uji pembacaan dokumen. Semua isi dikarang; tidak ada data orang nyata.

Tata letaknya meniru CV desain (Canva): dua kolom, kolom kiri berisi profil dan
keahlian, kolom kanan berisi pengalaman dan pendidikan.
"""

from __future__ import annotations

import pymupdf

NAME = "Raka Pradipta Wiguna"
EMAIL = "raka.wiguna@contoh.test"
PHONE = "081234500077"

LEFT_COLUMN = [
    ("h", NAME.upper()),
    ("p", f"Email : {EMAIL}"),
    ("p", f"Mobile : {PHONE}"),
    ("h", "ABOUT ME"),
    ("p", "Backend developer berbasis di Bandung dengan"),
    ("p", "fokus pada layanan API dan basis data."),
    ("h", "SKILLS"),
    ("p", "Programming Languages : Go, Python, SQL"),
    ("p", "Frameworks : FastAPI, Gin, Laravel"),
    ("p", "Database Systems : PostgreSQL, Redis"),
    ("p", "Tools : Docker, Git, Jira"),
    ("h", "CERTIFICATE"),
    ("p", "TOEFL ITP: 560"),
]

RIGHT_COLUMN = [
    ("h", "EXPERIENCE"),
    ("p", "BACKEND ENGINEER (PT. SINAR DATA NUSANTARA)"),
    ("p", "March 2022 - Present"),
    ("p", "Membangun layanan pembayaran dengan Go dan PostgreSQL."),
    ("p", "JUNIOR DEVELOPER IN CV. KODE KREATIF"),
    ("p", "Januari 2020 - Februari 2022 (2 years, 1 months)"),
    ("p", "Mengembangkan aplikasi web Laravel untuk klien UMKM."),
    ("p", "KETUA HIMPUNAN MAHASISWA INFORMATIKA"),
    ("p", "Agustus 2018 - Juli 2019"),
    ("p", "Memimpin 40 pengurus dan menyelenggarakan seminar."),
    ("h", "EDUCATION"),
    ("p", "POLITEKNIK NEGERI BANDUNG, GPA 3.58"),
    ("p", "Bachelor of Applied Science, Major in Informatics Engineering, 2019"),
    ("p", "SMK NEGERI 4 BANDUNG, Rekayasa Perangkat Lunak, 2015"),
]


def _write_column(page: pymupdf.Page, x: float, lines: list[tuple[str, str]]) -> None:
    y = 60.0
    for kind, text in lines:
        if kind == "h":
            y += 10
            page.insert_text((x, y), text, fontsize=13, fontname="helv")
            y += 20
        else:
            page.insert_text((x, y), text, fontsize=9.5, fontname="helv")
            y += 15


def text_cv_pdf() -> bytes:
    """PDF berteks, dua kolom."""
    doc = pymupdf.open()
    page = doc.new_page(width=595, height=842)
    page.draw_rect(pymupdf.Rect(0, 0, 230, 842), color=None, fill=(0.93, 0.95, 0.94))
    _write_column(page, 18, LEFT_COLUMN)
    _write_column(page, 250, RIGHT_COLUMN)
    data = doc.tobytes()
    doc.close()
    return data


def image_cv_pdf(dpi: int = 150) -> bytes:
    """PDF tanpa teks: setiap halaman hanya gambar (seperti ekspor Canva yang dikompres)."""
    with pymupdf.open(stream=text_cv_pdf(), filetype="pdf") as source:
        out = pymupdf.open()
        for page in source:
            pix = page.get_pixmap(dpi=dpi)
            target = out.new_page(width=page.rect.width, height=page.rect.height)
            target.insert_image(target.rect, pixmap=pix)
        data = out.tobytes()
        out.close()
    return data
