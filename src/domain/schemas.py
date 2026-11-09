"""
TIG Recruitment Screening - Canonical Pydantic v2 Domain Schemas
Kode Referensi RFC: SPEC-TIG-2026-RECRUIT-01
Doktrin: Anti-Slop, High Performance, Type-Safe, Deterministic
"""

from __future__ import annotations
from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, Field, model_validator


# ============================================================================
# 1. ENUMERASI STATUS & KLASIFIKASI SISTEM
# ============================================================================

class WorkModel(str, Enum):
    WFO = "WFO"
    HYBRID = "HYBRID"
    REMOTE = "REMOTE"


class EducationLevel(str, Enum):
    SMA_SMK = "SMA/SMK"
    D3 = "D3"
    D4_S1 = "D4/S1"
    S2 = "S2"
    S3 = "S3"
    ALL = "SEMUA_JENJANG"


class CampusTierLevel(str, Enum):
    TIER_1 = "TIER_1"
    TIER_2 = "TIER_2"
    TIER_3 = "TIER_3"
    UNLISTED = "UNLISTED"
    NEUTRALIZED = "NEUTRALIZED"


class VisualScoreBand(str, Enum):
    TINGGI = "Tinggi"      # >= 80
    SEDANG = "Sedang"      # 50 - 79
    RENDAH = "Rendah"      # < 50
    BELUM = "Belum Dinilai"


class RecruitmentStage(str, Enum):
    SELEKSI = "Seleksi"
    ASESMEN = "Asesmen"
    INTERVIEW = "Interview"
    SPK = "SPK"
    DITOLAK = "Ditolak"


class LanguageTestType(str, Enum):
    TOEFL_ITP = "TOEFL_ITP"
    TOEFL_IBT = "TOEFL_IBT"
    IELTS = "IELTS"
    TOEIC = "TOEIC"
    OTHER = "OTHER"


# ============================================================================
# 2. MODEL FORMULIR DATA TERSTRUKTUR KANDIDAT (FORM-FIRST GROUND TRUTH)
# ============================================================================

class LanguageCertification(BaseModel):
    test_type: LanguageTestType = Field(..., description="Jenis tes kecakapan bahasa terstandarisasi")
    score: float = Field(..., ge=0.0, description="Skor pencapaian sertifikasi")
    certificate_year: Optional[int] = Field(None, ge=1990, le=2035)


class EducationHistory(BaseModel):
    institution_name: str = Field(..., min_length=2, description="Nama perguruan tinggi / sekolah")
    degree_level: EducationLevel = Field(..., description="Jenjang gelar pendidikan")
    major: str = Field(..., min_length=2, description="Program studi / jurusan")
    gpa: float = Field(..., ge=0.0, le=4.0, description="Indeks Prestasi Kumulatif (skala 4.0)")
    graduation_year: int = Field(..., ge=1970, le=2035)


class WorkExperience(BaseModel):
    company_name: str = Field(..., min_length=1)
    job_title: str = Field(..., min_length=2)
    duration_months: int = Field(..., ge=0, description="Durasi dalam bulan")
    job_scope_description: str = Field(..., description="Uraian tanggung jawab, lingkup kerja, dan pencapaian")


class CandidateProjectPortfolio(BaseModel):
    project_name: str = Field(..., min_length=2)
    role_description: str = Field(..., min_length=5)
    technologies_used: List[str] = Field(default_factory=list)
    project_url: Optional[str] = None


class CandidatePreference(BaseModel):
    expected_salary: float = Field(..., ge=0.0, description="Ekspektasi gaji kotor bulanan (IDR)")
    current_domicile: str = Field(..., description="Kota / Kabupaten tempat tinggal saat ini")
    willing_to_relocate: bool = Field(default=True, description="Kesiapan relokasi / penempatan")


# --- Model Karantina Informasi Pribadi (PII) ---
class QuarantinedPersonalInfo(BaseModel):
    """
    Data yang dikarantina secara deterministik.
    Dilarang dialirkan ke mesin penalaran / prompt evaluasi AI.
    """
    candidate_id: str
    full_name: str
    phone_number: str
    email_address: str
    birth_date: Optional[str] = None
    gender: Optional[str] = None
    religion: Optional[str] = None
    social_media_links: List[str] = Field(default_factory=list)


# --- Model Data Formulir Pelamar yang Divalidasi ---
class CandidateFormSubmission(BaseModel):
    """
    Entitas data formulir sah yang telah diverifikasi dan dikirim kandidat.
    """
    application_id: str = Field(..., description="ID Unik Surat Lamaran")
    vacancy_id: str = Field(..., description="ID Posisi / Lowongan yang dilamar")
    is_fresh_graduate: bool = Field(default=False)
    educations: List[EducationHistory] = Field(..., min_length=1)
    experiences: List[WorkExperience] = Field(default_factory=list)
    portfolios: List[CandidateProjectPortfolio] = Field(default_factory=list)
    skills: List[str] = Field(..., min_length=1, description="Daftar keahlian teknis dan fungsional")
    languages: List[LanguageCertification] = Field(default_factory=list)
    preference: CandidatePreference
    priority_choice: Optional[int] = Field(default=None, ge=1, le=2, description="Pilihan prioritas untuk lowongan program")


# ============================================================================
# 3. MODEL PERSYARATAN LOWONGAN KERJA (JOB REQUIREMENTS)
# ============================================================================

class DimensionWeights(BaseModel):
    weight_skills: float = Field(default=0.40, ge=0.0, le=1.0)
    weight_experience: float = Field(default=0.35, ge=0.0, le=1.0)
    weight_education: float = Field(default=0.15, ge=0.0, le=1.0)
    weight_preference: float = Field(default=0.10, ge=0.0, le=1.0)

    @model_validator(mode="after")
    def verify_sum_to_one(self) -> DimensionWeights:
        total = round(self.weight_skills + self.weight_experience + self.weight_education + self.weight_preference, 4)
        if abs(total - 1.0) > 1e-4:
            raise ValueError(f"Total bobot 4 dimensi wajib bernilai 1.0 (100%), nilai saat ini: {total}")
        return self


class CampusTierConfig(BaseModel):
    tier_1_institutions: List[str] = Field(default_factory=list)
    tier_2_institutions: List[str] = Field(default_factory=list)
    tier_3_institutions: List[str] = Field(default_factory=list)

    def is_empty(self) -> bool:
        return (
            len(self.tier_1_institutions) == 0
            and len(self.tier_2_institutions) == 0
            and len(self.tier_3_institutions) == 0
        )


class JobPositionRequirement(BaseModel):
    vacancy_id: str
    position_title: str
    is_program_vacancy: bool = Field(default=False, description="True jika program gabungan / multi-posisi")
    required_education_level: EducationLevel = Field(default=EducationLevel.D4_S1)
    minimum_gpa: float = Field(3.00, ge=0.0, le=4.0)
    recommended_majors: List[str] = Field(default_factory=list)
    required_experience_months: int = Field(0, ge=0)
    key_competencies: List[str] = Field(..., min_length=1)
    key_qualifications: List[str] = Field(default_factory=list)
    work_location: str = Field(..., description="Lokasi penugasan (contoh: Jakarta Selatan)")
    work_model: WorkModel = Field(default=WorkModel.WFO)
    salary_bracket_min: float = Field(..., ge=0.0)
    salary_bracket_max: float = Field(..., ge=0.0)
    weights: DimensionWeights = Field(default_factory=DimensionWeights)
    campus_tiers: CampusTierConfig = Field(default_factory=CampusTierConfig)

    @model_validator(mode="after")
    def verify_salary_bracket(self) -> JobPositionRequirement:
        if self.salary_bracket_min > self.salary_bracket_max:
            raise ValueError("salary_bracket_min tidak boleh melampaui salary_bracket_max")
        return self


# ============================================================================
# 4. MODEL KELUARAN EVALUASI & SINTESIS SKOR (SCORE DOSSIER)
# ============================================================================

class SubScoreDetail(BaseModel):
    score_skills: float = Field(..., ge=0.0, le=100.0, description="Keahlian & Kompetensi (Sub-skor 1)")
    score_experience: float = Field(..., ge=0.0, le=100.0, description="Pengalaman Kerja (Sub-skor 2)")
    score_education: float = Field(..., ge=0.0, le=100.0, description="Pendidikan & IPK (Sub-skor 3)")
    score_preference: float = Field(..., ge=0.0, le=100.0, description="Preferensi & Kondisi Kerja (Sub-skor 4)")


class CandidateScoreDossier(BaseModel):
    application_id: str
    vacancy_id: str
    final_score: int = Field(..., ge=0, le=100, description="Skor Agregat Akhir (0-100, dibulatkan)")
    visual_band: VisualScoreBand = Field(..., description="Klasifikasi visual untuk filter dan antarmuka HR")
    sub_scores: SubScoreDetail
    resolved_campus_tier: CampusTierLevel = Field(default=CampusTierLevel.NEUTRALIZED)
    executive_summary: str = Field(..., min_length=10, description="Ringkasan eksekutif kecocokan kandidat")
    kelebihan: List[str] = Field(..., min_length=1, description="Daftar keunggulan & kekuatan utama kandidat")
    kekurangan: List[str] = Field(..., min_length=1, description="Daftar catatan kesenjangan & kekurangan kandidat")
    evaluation_stage: RecruitmentStage = Field(default=RecruitmentStage.SELEKSI)

    @classmethod
    def compute_visual_band(cls, score: int) -> VisualScoreBand:
        if score >= 80:
            return VisualScoreBand.TINGGI
        elif score >= 50:
            return VisualScoreBand.SEDANG
        else:
            return VisualScoreBand.RENDAH


class PositionOptionScore(BaseModel):
    position_title: str
    score: int = Field(..., ge=0, le=100)
    priority_level: int = Field(..., ge=1, le=2)
    is_fallback_score: bool = Field(default=False)
    brief_rationale: str


class MultiPositionProgramDossier(BaseModel):
    application_id: str
    program_id: str
    primary_position_title: str
    primary_score: int = Field(..., ge=0, le=100)
    primary_visual_band: VisualScoreBand
    ranked_options: List[PositionOptionScore] = Field(..., min_length=1)
    executive_summary: str


# ============================================================================
# 5. ALIAS KANONIKAL TIPE DATA INTI (COMPLIANCE MAPPING)
# ============================================================================
CandidateForm = CandidateFormSubmission
JobRequirements = JobPositionRequirement
ScoreDossier = CandidateScoreDossier
