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
GRADUATION_YEAR_REGEX = re.compile(r"(?:lulus|graduated|graduation)\s*(?:tahun)?\s*[:=]?\s*((?:19|20)\d{2})", re.IGNORECASE)

SALARY_REGEX = re.compile(
    r"(?:gaji|salary)[^\d\n]{0,30}?(\d{1,3}(?:[.,]\d{3})+|\d+(?:[.,]\d+)?)\s*(juta|jt)?",
    re.IGNORECASE,
)
DOMICILE_REGEX = re.compile(r"domisili\s*[:=]?\s*([A-Za-z][A-Za-z ]{1,40}?)\s*(?=[,.;\n]|$)", re.IGNORECASE)

MAJOR_PATTERNS = [
    (("teknik informatika", "informatics engineering"), "Teknik Informatika"),
    (("sistem informasi", "information systems"), "Sistem Informasi"),
    (("ilmu komputer", "computer science"), "Ilmu Komputer"),
    (("sains data", "data science", "statistika", "statistics"), "Sains Data"),
    (("manajemen bisnis", "business management"), "Manajemen Bisnis"),
]

CAMPUS_PATTERNS = [
    (("institut teknologi bandung", "itb"), "Institut Teknologi Bandung"),
    (("universitas gadjah mada", "ugm"), "Universitas Gadjah Mada"),
    (("telkom university", "universitas telkom"), "Universitas Telkom"),
    (("universitas padjadjaran", "unpad"), "Universitas Padjadjaran"),
    (("universitas indonesia",), "Universitas Indonesia"),
]

KNOWN_TECH_SKILLS = [
    "Python", "Golang", "Go", "Java", "JavaScript", "TypeScript", "Node.js", "React",
    "Vue.js", "Angular", "PHP", "Laravel", "PostgreSQL", "MySQL", "MongoDB", "Redis",
    "Docker", "Kubernetes", "AWS", "GCP", "Azure", "CI/CD", "Git", "REST API", "gRPC",
    "GraphQL", "Microservices", "Kafka", "RabbitMQ", "SQL", "Pandas", "NumPy",
    "Tableau", "Power BI", "Data Analysis", "Machine Learning", "TensorFlow", "PyTorch",
    "Scrum", "Agile", "Linux", "HTML", "CSS", "Tailwind", "Next.js", "FastAPI", "Django"
]


# Rule Screening Bagian 1 poin 2: CV hasil scan/gambar tidak dapat dibaca dan
# kandidat mengisi formulir secara manual.
UNREADABLE_CV_MESSAGE = (
    "CV ini berupa gambar atau hasil scan sehingga isinya tidak dapat dibaca. "
    "Silakan isi formulir secara manual, atau unggah CV yang teksnya bisa dipilih "
    "(misalnya ekspor ulang dari Canva/Word sebagai PDF biasa, bukan PDF terkompresi gambar)."
)
MIN_READABLE_CHARS = 30


def has_readable_text(text: str) -> bool:
    """True bila teks hasil ekstraksi cukup untuk dibaca (bukan CV gambar/scan)."""
    return sum(ch.isalnum() for ch in text) >= MIN_READABLE_CHARS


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


def _parse_expected_salary(cv_text: str) -> Optional[float]:
    """Membaca ekspektasi gaji bulanan (IDR) bila CV menyebutnya secara eksplisit."""
    match = SALARY_REGEX.search(cv_text)
    if not match:
        return None
    number, unit = match.group(1), match.group(2)
    if unit:
        value = float(number.replace(",", "."))
        return value * 1_000_000
    value = float(re.sub(r"[.,]", "", number))
    # Angka di bawah 100 ribu tanpa satuan tidak masuk akal sebagai gaji bulanan
    return value if value >= 100_000 else None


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

    # Kolom yang tidak ditemukan di CV dibiarkan kosong (None / "" / []), tidak
    # pernah diisi nilai bawaan. Lihat PRD F-02 dan audit G-02.
    found: List[str] = []

    candidate_name = ""
    for line in lines[:5]:
        # "Rizky Pratama, S.Kom." -> "Rizky Pratama"; gelar di belakang koma diabaikan
        head = line.split(",")[0].strip()
        if (
            len(head.split()) in (2, 3, 4)
            and not any(char in head for char in "@/:|.!?()")
            and not any(c.isdigit() for c in head)
        ):
            candidate_name = head.title()
            break
    if candidate_name:
        found.append("full_name")
    if email:
        found.append("email_address")
    if phone:
        found.append("phone_number")

    # 2. IPK & Bahasa
    gpa: Optional[float] = None
    gpa_match = GPA_REGEX.search(cv_text)
    if gpa_match:
        try:
            parsed_gpa = float(gpa_match.group(1).replace(",", "."))
            if 0.0 <= parsed_gpa <= 4.0:
                gpa = parsed_gpa
        except ValueError:
            pass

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

    # 4. Jenjang Pendidikan
    degree_level = ""
    if re.search(r"\b(?:s3|doktor|doctor|ph\.?d)\b", text_lower):
        degree_level = EducationLevel.S3.value
    elif re.search(r"\b(?:s2|magister|master)\b", text_lower):
        degree_level = EducationLevel.S2.value
    elif re.search(r"\b(?:s1|d4|sarjana|bachelor)\b", text_lower):
        degree_level = EducationLevel.D4_S1.value
    elif re.search(r"\b(?:d3|diploma)\b", text_lower):
        degree_level = EducationLevel.D3.value
    elif re.search(r"\b(?:sma|smk)\b", text_lower):
        degree_level = EducationLevel.SMA_SMK.value

    major = ""
    for keywords, label in MAJOR_PATTERNS:
        if any(re.search(r"\b" + re.escape(k) + r"\b", text_lower) for k in keywords):
            major = label
            break

    campus = ""
    for keywords, label in CAMPUS_PATTERNS:
        if any(re.search(r"\b" + re.escape(k) + r"\b", text_lower) for k in keywords):
            campus = label
            break

    graduation_year: Optional[int] = None
    grad_match = GRADUATION_YEAR_REGEX.search(cv_text)
    if grad_match:
        graduation_year = int(grad_match.group(1))

    education = {
        "institution_name": campus,
        "degree_level": degree_level,
        "major": major,
        "gpa": gpa,
        "graduation_year": graduation_year,
    }
    for key, value in education.items():
        if value not in (None, ""):
            found.append(f"educations.0.{key}")
    if detected_skills:
        found.append("skills")
    if languages:
        found.append("languages")

    expected_salary = _parse_expected_salary(cv_text)
    if expected_salary is not None:
        found.append("preference.expected_salary")

    domicile = ""
    domicile_match = DOMICILE_REGEX.search(cv_text)
    if domicile_match:
        domicile = domicile_match.group(1).strip()
        found.append("preference.current_domicile")

    # 5. Draf formulir untuk ditinjau kandidat. Pengalaman kerja tidak
    # diekstrak dan selalu dikosongkan untuk diisi kandidat.
    draft_form: Dict[str, Any] = {
        "application_id": application_id,
        "vacancy_id": vacancy_id,
        "full_name": candidate_name,
        "email_address": email,
        "phone_number": phone,
        "is_fresh_graduate": False,
        "educations": [education],
        "experiences": [],
        "portfolios": [],
        "skills": detected_skills,
        "languages": languages,
        "preference": {
            "expected_salary": expected_salary,
            "current_domicile": domicile,
            "willing_to_relocate": True,
        },
        "priority_choice": None,
        "autofilled_fields": found,
    }

    return draft_form
