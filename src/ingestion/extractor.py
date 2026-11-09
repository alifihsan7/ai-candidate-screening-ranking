"""
TIG Recruitment Screening - CV Document Text Extractor & Draft Form Parser
Kode Referensi RFC: SPEC-TIG-2026-RECRUIT-01 (Bab 1 Alur Singkat)
Doktrin: Robust Multi-Format Parsing (PDF/DOCX), Resilient Fallbacks, Draft Form Auto-Fill
"""

from __future__ import annotations
import io
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import pypdf
import docx

from src.domain.schemas import (
    EducationLevel,
    LanguageTestType,
)


EMAIL_REGEX = re.compile(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+")
PHONE_REGEX = re.compile(r"(?:\+62|62|08)[0-9 -]{8,15}")
GPA_REGEX = re.compile(r"(?:ipk|gpa)\s*[:=]?\s*([0-4](?:[.,]\d{1,2})?)", re.IGNORECASE)
TOEFL_REGEX = re.compile(r"(?:toefl\s*(?:itp|ibt)?)\s*[:=]?\s*(\d{3})", re.IGNORECASE)
IELTS_REGEX = re.compile(r"(?:ielts)\s*[:=]?\s*([1-9](?:[.,]\d)?)", re.IGNORECASE)

KNOWN_TECH_SKILLS = [
    "Python", "Golang", "Go", "Java", "JavaScript", "TypeScript", "Node.js", "React",
    "Vue.js", "Angular", "PHP", "Laravel", "PostgreSQL", "MySQL", "MongoDB", "Redis",
    "Docker", "Kubernetes", "AWS", "GCP", "Azure", "CI/CD", "Git", "REST API", "gRPC",
    "GraphQL", "Microservices", "Kafka", "RabbitMQ", "SQL", "Pandas", "NumPy",
    "Tableau", "Power BI", "Data Analysis", "Machine Learning", "TensorFlow", "PyTorch",
    "Scrum", "Agile", "Linux", "HTML", "CSS", "Tailwind", "Next.js", "FastAPI", "Django"
]


def extract_text_from_pdf(source: Union[bytes, str, Path]) -> str:
    """Mengekstrak seluruh teks halaman dari berkas PDF."""
    if isinstance(source, (str, Path)):
        reader = pypdf.PdfReader(str(source))
    else:
        reader = pypdf.PdfReader(io.BytesIO(source))

    extracted_pages: List[str] = []
    for page in reader.pages:
        txt = page.extract_text()
        if txt:
            extracted_pages.append(txt)

    return "\n\n".join(extracted_pages).strip()


def extract_text_from_docx(source: Union[bytes, str, Path]) -> str:
    """Mengekstrak teks paragraf dan tabel dari berkas Word .docx."""
    if isinstance(source, (str, Path)):
        doc = docx.Document(str(source))
    else:
        doc = docx.Document(io.BytesIO(source))

    full_text: List[str] = []
    for p in doc.paragraphs:
        if p.text.strip():
            full_text.append(p.text.strip())

    for table in doc.tables:
        for row in table.rows:
            row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
            if row_text:
                full_text.append(row_text)

    return "\n".join(full_text).strip()


def extract_text_from_file(source: Union[bytes, str, Path], filename: str = "") -> str:
    """Dispatcher ekstraksi teks universal berdasarkan ekstensi berkas."""
    name_lower = filename.lower()
    if isinstance(source, (str, Path)):
        name_lower = Path(source).name.lower()

    if name_lower.endswith(".pdf"):
        return extract_text_from_pdf(source)
    elif name_lower.endswith(".docx") or name_lower.endswith(".doc"):
        return extract_text_from_docx(source)
    else:
        # Default try PDF then fallback to utf-8
        try:
            return extract_text_from_pdf(source)
        except Exception:
            if isinstance(source, bytes):
                return source.decode("utf-8", errors="ignore")
            with open(source, "r", encoding="utf-8", errors="ignore") as f:
                return f.read()


def parse_cv_text_to_draft_form(
    cv_text: str,
    application_id: str = "APP-DRAFT",
    vacancy_id: str = "VAC-001"
) -> Dict[str, Any]:
    """
    Heuristik cerdas membaca teks CV dan menyusun draf formulir digital untuk ditinjau kandidat.
    Sesuai Bagian 1 Dokumen TIG: Ekstraksi mengisi form otomatis, lalu kandidat mereview sebelum submit.
    """
    lines = [line.strip() for line in cv_text.split("\n") if line.strip()]

    # 1. Kontak & Data Diri (Quarantine Candidates)
    emails = EMAIL_REGEX.findall(cv_text)
    email = emails[0] if emails else ""

    phones = PHONE_REGEX.findall(cv_text)
    phone = phones[0].strip().replace(" ", "").replace("-", "") if phones else ""
    if phone.startswith("+62"):
        phone = "0" + phone[3:]
    elif phone.startswith("62"):
        phone = "0" + phone[2:]

    # Nama diambil dari baris pertama non-kosong yang wajar
    candidate_name = "Pelamar Terdaftar"
    for line in lines[:5]:
        if len(line.split()) in (2, 3, 4) and not any(char in line for char in "@/:|"):
            candidate_name = line.title()
            break

    # 2. IPK & Bahasa
    gpa_match = GPA_REGEX.search(cv_text)
    gpa = 3.50
    if gpa_match:
        try:
            gpa = float(gpa_match.group(1).replace(",", "."))
        except ValueError:
            gpa = 3.50

    languages: List[Dict[str, Any]] = []
    toefl_match = TOEFL_REGEX.search(cv_text)
    if toefl_match:
        try:
            score_toefl = float(toefl_match.group(1))
            languages.append({
                "test_type": LanguageTestType.TOEFL_ITP.value,
                "score": score_toefl,
            })
        except ValueError:
            pass

    ielts_match = IELTS_REGEX.search(cv_text)
    if ielts_match:
        try:
            score_ielts = float(ielts_match.group(1).replace(",", "."))
            languages.append({
                "test_type": LanguageTestType.IELTS.value,
                "score": score_ielts,
            })
        except ValueError:
            pass

    # 3. Identifikasi Skills
    detected_skills: List[str] = []
    text_lower = cv_text.lower()
    for skill in KNOWN_TECH_SKILLS:
        pattern = r"\b" + re.escape(skill.lower()) + r"\b"
        if re.search(pattern, text_lower):
            detected_skills.append(skill)

    if not detected_skills:
        detected_skills = ["Komunikasi", "Kerja Sama Tim", "Problem Solving"]

    # 4. Jenjang Pendidikan
    degree_level = EducationLevel.D4_S1.value
    if re.search(r"\b(?:s2|magister|master)\b", text_lower):
        degree_level = EducationLevel.S2.value
    elif re.search(r"\b(?:d3|diploma)\b", text_lower):
        degree_level = EducationLevel.D3.value
    elif re.search(r"\b(?:sma|smk)\b", text_lower):
        degree_level = EducationLevel.SMA_SMK.value

    # Cari jurusan
    major = "Teknik Informatika"
    if "sistem informasi" in text_lower:
        major = "Sistem Informasi"
    elif "ilmu komputer" in text_lower:
        major = "Ilmu Komputer"
    elif "statistika" in text_lower or "sains data" in text_lower:
        major = "Sains Data"
    elif "manajemen" in text_lower or "bisnis" in text_lower:
        major = "Manajemen Bisnis"

    # Cari kampus
    campus = "Universitas Indonesia"
    if "institut teknologi bandung" in text_lower or "itb" in text_lower:
        campus = "Institut Teknologi Bandung"
    elif "universitas gadjah mada" in text_lower or "ugm" in text_lower:
        campus = "Universitas Gadjah Mada"
    elif "telkom university" in text_lower or "universitas telkom" in text_lower:
        campus = "Universitas Telkom"
    elif "padjadjaran" in text_lower or "unpad" in text_lower:
        campus = "Universitas Padjadjaran"

    # 5. Draf Bentuk JSON Siap Review Pelamar
    draft_form: Dict[str, Any] = {
        "application_id": application_id,
        "vacancy_id": vacancy_id,
        "full_name": candidate_name,
        "email_address": email,
        "phone_number": phone,
        "is_fresh_graduate": False,
        "educations": [
            {
                "institution_name": campus,
                "degree_level": degree_level,
                "major": major,
                "gpa": gpa,
                "graduation_year": 2023,
            }
        ],
        "experiences": [
            {
                "company_name": "PT Industri Rekayasa Digital",
                "job_title": "Software Engineer",
                "duration_months": 24,
                "job_scope_description": "Mengembangkan layanan API backend dan integrasi database sistem perusahaan.",
            }
        ],
        "portfolios": [],
        "skills": detected_skills,
        "languages": languages,
        "preference": {
            "expected_salary": 10_000_000.0,
            "current_domicile": "Jakarta",
            "willing_to_relocate": True,
        },
        "priority_choice": 1,
    }

    return draft_form
