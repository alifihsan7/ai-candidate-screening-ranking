"""
TIG Recruitment Screening - Canonical Pydantic v2 Domain Schemas
Kode Referensi RFC: SPEC-TIG-2026-RECRUIT-01
Doktrin: Anti-Slop, High Performance, Type-Safe, Deterministic
"""

from __future__ import annotations
import re
from enum import Enum
from typing import Any, List, Optional
from pydantic import BaseModel, Field, field_validator, model_validator


# Enumerasi status & klasifikasi sistem

class WorkModel(str, Enum):
    WFO = "WFO"
    HYBRID = "HYBRID"
    REMOTE = "REMOTE"


_BONUS_PREFIX = re.compile(r"^\s*nilai\s+tambah\s*[:\-–—]\s*", re.IGNORECASE)


def bonus_text(qualification: str) -> Optional[str]:
    """Isi kualifikasi berawalan "Nilai tambah:" tanpa awalannya, atau None bila kualifikasi biasa.

    Nilai tambah adalah bonus: boleh menaikkan penilaian, tetapi tidak pernah menjadi kekurangan.
    """
    match = _BONUS_PREFIX.match(qualification)
    if not match:
        return None
    return qualification[match.end():].strip() or qualification.strip()


_DUTY_PREFIX = re.compile(r"^\s*tanggung\s+jawab\s*[:\-–—]\s*", re.IGNORECASE)


def is_duty(qualification: str) -> bool:
    """Item berawalan "Tanggung jawab:" adalah deskripsi peran untuk pelamar, bukan bukti yang dinilai dari kandidat."""
    return bool(_DUTY_PREFIX.match(qualification))


def scored_qualifications(qualifications: List[str]) -> List[str]:
    """Kualifikasi yang dikirim ke Jev sebagai konteks: tanpa tanggung jawab."""
    return [q for q in qualifications if not is_duty(q)]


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


# Model formulir data terstruktur kandidat

class LanguageCertification(BaseModel):
    test_type: LanguageTestType = Field(..., description="Jenis tes kecakapan bahasa terstandarisasi")
    score: Optional[float] = Field(default=None, ge=0.0, description="Skor pencapaian sertifikasi; boleh kosong bila jenis OTHER punya level")
    level: Optional[str] = Field(
        default=None,
        max_length=20,
        description="Level berupa huruf atau tingkat (misalnya N2, B2) untuk jenis OTHER; diabaikan untuk jenis lain",
    )
    certificate_year: Optional[int] = Field(default=None, ge=1990, le=2035)
    test_name: Optional[str] = Field(
        default=None,
        max_length=60,
        description="Nama sertifikasi bila jenis tes OTHER (misalnya JLPT, HSK); diabaikan untuk jenis lain",
    )

    @model_validator(mode="after")
    def keep_name_only_for_other(self) -> "LanguageCertification":
        is_other = self.test_type == LanguageTestType.OTHER
        name = (self.test_name or "").strip()
        level = (self.level or "").strip()
        self.test_name = name if is_other and name else None
        self.level = level if is_other and level else None
        if self.score is None and not self.level:
            raise ValueError("Skor wajib diisi; untuk sertifikasi lainnya boleh diganti level")
        return self

    @model_validator(mode="before")
    @classmethod
    def normalize_test_type(cls, data: Any) -> Any:
        if isinstance(data, dict):
            tt = data.get("test_type")
            if isinstance(tt, str):
                cleaned = tt.strip().upper().replace(" ", "_").replace("-", "_")
                if cleaned in ("TOEFL_ITP", "TOEFLITP", "ITP", "TOEFL"):
                    data["test_type"] = LanguageTestType.TOEFL_ITP
                elif cleaned in ("TOEFL_IBT", "TOEFLIBT", "IBT"):
                    data["test_type"] = LanguageTestType.TOEFL_IBT
                elif "IELTS" in cleaned:
                    data["test_type"] = LanguageTestType.IELTS
                elif "TOEIC" in cleaned:
                    data["test_type"] = LanguageTestType.TOEIC
                elif cleaned in [e.value for e in LanguageTestType]:
                    data["test_type"] = LanguageTestType(cleaned)
                else:
                    data["test_type"] = LanguageTestType.OTHER
        return data


class EducationHistory(BaseModel):
    institution_name: str = Field(..., min_length=2, description="Nama perguruan tinggi / sekolah")
    degree_level: EducationLevel = Field(..., description="Jenjang gelar pendidikan")
    major: str = Field(default="", description="Program studi / jurusan")
    major_field: Optional[str] = Field(default=None, description="Alias untuk major")
    gpa: Optional[float] = Field(default=None, ge=0.0, le=4.0, description="Indeks Prestasi Kumulatif (skala 4.0); boleh kosong untuk SMA/SMK")
    graduation_year: int = Field(..., ge=1970, le=2035)

    @model_validator(mode="after")
    def require_gpa_above_high_school(self) -> EducationHistory:
        if self.gpa is None and self.degree_level != EducationLevel.SMA_SMK:
            raise ValueError("IPK wajib diisi kecuali untuk jenjang SMA/SMK")
        return self

    @model_validator(mode="before")
    @classmethod
    def populate_major(cls, data: Any) -> Any:
        if isinstance(data, dict):
            if "major_field" in data and not data.get("major"):
                data["major"] = data["major_field"]
            elif "major" in data and not data.get("major_field"):
                data["major_field"] = data["major"]
        return data


class WorkExperience(BaseModel):
    company_name: str = Field(..., min_length=1)
    job_title: str = Field(..., min_length=2)
    duration_months: int = Field(default=0, ge=0, description="Durasi dalam bulan")
    job_scope_description: str = Field(..., description="Uraian tanggung jawab, lingkup kerja, dan pencapaian")
    start_year: Optional[int] = None
    start_month: Optional[int] = None
    end_year: Optional[int] = None
    end_month: Optional[int] = None
    is_current: Optional[bool] = False

    @model_validator(mode="before")
    @classmethod
    def compute_duration(cls, data: Any) -> Any:
        if isinstance(data, dict):
            if "duration_months" not in data or data["duration_months"] is None or data["duration_months"] == 0:
                s_yr = data.get("start_year")
                s_mo = data.get("start_month", 1) or 1
                e_yr = data.get("end_year")
                e_mo = data.get("end_month", 1) or 1
                if s_yr is not None and e_yr is not None:
                    calc_months = (e_yr - s_yr) * 12 + (e_mo - s_mo)
                    data["duration_months"] = max(0, calc_months)
        return data


class CandidateProjectPortfolio(BaseModel):
    project_name: str = Field(..., min_length=2)
    role_description: str = Field(default="", description="Peran dan hasil proyek; boleh kosong bila CV tidak menyebutnya")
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
    social_media_links: List[str] = Field(
        default_factory=list,
        description="Tautan profil dan portofolio (LinkedIn, GitHub, situs portofolio); hanya untuk Recruiter, tidak dinilai",
    )

    @field_validator("social_media_links", mode="before")
    @classmethod
    def _clean_links(cls, value: Any) -> List[str]:
        """Paling banyak 5 tautan http(s), masing-masing tanpa spasi dan maksimal 300 karakter."""
        if value is None:
            return []
        if not isinstance(value, list):
            raise ValueError("Tautan profil harus berupa daftar.")
        links: List[str] = []
        for item in value:
            link = str(item or "").strip()
            if not link:
                continue
            if not re.match(r"(?i)https?://", link):
                link = "https://" + link
            if len(link) > 300 or re.search(r"\s", link) or not re.match(r"(?i)https?://[^/\s]+\.[^/\s]+", link):
                raise ValueError(f"Tautan tidak valid: {link[:60]}")
            if link not in links:
                links.append(link)
        if len(links) > 5:
            raise ValueError("Tautan profil paling banyak 5.")
        return links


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


# Model persyaratan lowongan kerja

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
    program_id: Optional[str] = Field(default=None, description="ID program; semua opsi posisi satu program berbagi ID ini")
    is_open: bool = Field(default=True, description="False = lowongan ditutup dan tidak tampil ke pelamar")
    is_archived: bool = Field(default=False, description="True = diarsipkan: ditutup, disembunyikan dari daftar utama Recruiter, data kandidat tetap tersimpan")
    required_education_level: EducationLevel = Field(default=EducationLevel.D4_S1)
    minimum_gpa: float = Field(default=3.00, ge=0.0, le=4.0)
    recommended_majors: List[str] = Field(default_factory=list)
    required_experience_months: int = Field(default=0, ge=0)
    experience_requirements: List[str] = Field(default_factory=list, description="Poin pengalaman yang dicari; hanya tampilan, tidak dikirim ke Jev")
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


# Model keluaran evaluasi & sintesis skor

class SubScoreDetail(BaseModel):
    score_skills: float = Field(..., ge=0.0, le=100.0, description="Keahlian & Kompetensi (Sub-skor 1)")
    score_experience: float = Field(..., ge=0.0, le=100.0, description="Pengalaman Kerja (Sub-skor 2)")
    score_education: float = Field(..., ge=0.0, le=100.0, description="Pendidikan & IPK (Sub-skor 3)")
    score_preference: float = Field(..., ge=0.0, le=100.0, description="Preferensi & Kondisi Kerja (Sub-skor 4)")


class CandidateScoreDossier(BaseModel):
    application_id: str
    vacancy_id: str
    final_score: Optional[int] = Field(
        default=None, ge=0, le=100, description="Skor akhir 0-100; None selama belum dinilai"
    )
    visual_band: VisualScoreBand = Field(..., description="Klasifikasi visual untuk filter dan antarmuka HR")
    sub_scores: Optional[SubScoreDetail] = Field(
        default=None, description="None bila belum dinilai. Pada lowongan program berisi rincian opsi utama, bukan dasar skor akhir"
    )
    resolved_campus_tier: CampusTierLevel = Field(default=CampusTierLevel.NEUTRALIZED)
    executive_summary: str = Field(default="", description="Ringkasan kecocokan kandidat")
    kelebihan: List[str] = Field(default_factory=list, description="Daftar keunggulan & kekuatan utama kandidat")
    kekurangan: List[str] = Field(default_factory=list, description="Daftar catatan kesenjangan & kekurangan kandidat")
    evaluation_stage: RecruitmentStage = Field(default=RecruitmentStage.SELEKSI)
    scoring_engine: str = Field(default="legacy", description="Mesin yang menghasilkan skor: legacy atau jev")
    assessment_id: Optional[str] = Field(default=None, description="ID catatan penilaian Jev")
    narrative_source: Optional[str] = Field(
        default=None,
        description="Model AI generatif yang menulis ringkasan, kelebihan, dan kekurangan; None = disusun kode",
    )
    is_stale: bool = Field(
        default=False, description="True bila persyaratan lowongan berubah setelah kandidat dinilai"
    )
    applied_vacancy_id: Optional[str] = Field(
        default=None, description="Lowongan yang dilamar (untuk program bisa berbeda dari vacancy_id utama)"
    )
    requested_priority_ids: List[str] = Field(
        default_factory=list, description="Urutan prioritas yang dipilih kandidat pada lowongan program"
    )
    assessment_status: str = Field(
        default="selesai", description="selesai | menunggu | gagal"
    )
    assessment_attempts: int = Field(default=0, ge=0)
    assessment_error: Optional[str] = Field(default=None, description="Penyebab gagal, tanpa data kandidat")
    program_options: List["PositionOptionScore"] = Field(
        default_factory=list, description="Skor semua opsi posisi untuk lowongan program"
    )

    @property
    def candidate_id(self) -> str:
        return self.application_id

    @classmethod
    def compute_visual_band(cls, score: Optional[int]) -> VisualScoreBand:
        if score is None:
            return VisualScoreBand.BELUM
        if score >= 80:
            return VisualScoreBand.TINGGI
        elif score >= 50:
            return VisualScoreBand.SEDANG
        else:
            return VisualScoreBand.RENDAH


class SubmissionReceipt(BaseModel):
    """Yang dikembalikan ke pelamar: tanda terima, tanpa skor atau penilaian."""

    application_id: str
    vacancy_id: str
    evaluation_stage: RecruitmentStage = RecruitmentStage.SELEKSI
    message: str = "Lamaran diterima dan akan ditinjau Recruiter."


class PositionOptionScore(BaseModel):
    position_title: str
    vacancy_id: Optional[str] = None
    score: int = Field(..., ge=0, le=100)
    priority_level: Optional[int] = Field(default=None, ge=1, le=2, description="1/2 untuk dua prioritas; None untuk opsi lain")
    is_fallback_score: bool = Field(default=False)
    is_auto_priority: bool = Field(default=False, description="True bila prioritas ditetapkan sistem, bukan dipilih kandidat")
    brief_rationale: str


class MultiPositionProgramDossier(BaseModel):
    application_id: str
    program_id: str
    primary_position_title: str
    primary_score: Optional[int] = Field(default=None, ge=0, le=100)
    primary_visual_band: VisualScoreBand
    ranked_options: List[PositionOptionScore] = Field(default_factory=list)
    option_scores: List[PositionOptionScore] = Field(default_factory=list)
    primary_dossier: Optional[CandidateScoreDossier] = None
    executive_summary: str

    @property
    def candidate_id(self) -> str:
        return self.application_id

    @model_validator(mode="after")
    def sync_ranked_and_option_scores(self) -> MultiPositionProgramDossier:
        if not self.option_scores and self.ranked_options:
            self.option_scores = list(self.ranked_options)
        elif not self.ranked_options and self.option_scores:
            self.ranked_options = list(self.option_scores)
        return self


CandidateScoreDossier.model_rebuild()


# Alias kanonikal tipe data inti
CandidateForm = CandidateFormSubmission
JobRequirements = JobPositionRequirement
ScoreDossier = CandidateScoreDossier
