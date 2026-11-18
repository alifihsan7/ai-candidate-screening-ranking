"""
Unit tests for Domain Schemas, Campus Tier Resolver, and 4-Dimension Scoring Engine.
Adheres strictly to SPEC-TIG-2026-RECRUIT-01.
Doktrin: Anti-Slop, Pure Mathematical Precision, Zero Auto-Reject, Privacy Isolation
"""

from __future__ import annotations
import pytest
from pydantic import ValidationError

from src.domain.schemas import (
    CandidateForm,
    CandidateFormSubmission,
    CandidatePreference,
    CandidateProjectPortfolio,
    CandidateScoreDossier,
    CampusTierConfig,
    CampusTierLevel,
    DimensionWeights,
    EducationHistory,
    EducationLevel,
    JobPositionRequirement,
    JobRequirements,
    LanguageCertification,
    LanguageTestType,
    MultiPositionProgramDossier,
    PositionOptionScore,
    QuarantinedPersonalInfo,
    RecruitmentStage,
    ScoreDossier,
    SubScoreDetail,
    VisualScoreBand,
    WorkExperience,
    WorkModel,
)


# ============================================================================
# 1. TEST CONSTRAINTS & PYDANTIC V2 SCHEMAS (TC-01, TC-08, TC-12)
# ============================================================================

def test_dimension_weights_sum_to_one():
    """TC-01: Bobot 4 dimensi wajib berjumlah 1.0 (100%)."""
    weights = DimensionWeights(
        weight_skills=0.40,
        weight_experience=0.35,
        weight_education=0.15,
        weight_preference=0.10,
    )
    assert round(weights.weight_skills + weights.weight_experience + weights.weight_education + weights.weight_preference, 2) == 1.0

    # Total > 1.0 wajib melempar ValidationError
    with pytest.raises(ValidationError):
        DimensionWeights(
            weight_skills=0.50,
            weight_experience=0.50,
            weight_education=0.10,
            weight_preference=0.10,
        )

    # Total < 1.0 wajib melempar ValidationError
    with pytest.raises(ValidationError):
        DimensionWeights(
            weight_skills=0.30,
            weight_experience=0.30,
            weight_education=0.15,
            weight_preference=0.10,
        )


def test_job_position_requirement_salary_validation():
    """TC-08: salary_bracket_min tidak boleh melampaui salary_bracket_max."""
    # Valid bracket
    valid_req = JobPositionRequirement(
        vacancy_id="JOB-001",
        position_title="Software Engineer",
        work_location="Jakarta",
        salary_bracket_min=10_000_000,
        salary_bracket_max=15_000_000,
        key_competencies=["Python"],
    )
    assert valid_req.salary_bracket_min == 10_000_000

    # Invalid bracket (min > max) melempar ValidationError
    with pytest.raises(ValidationError):
        JobPositionRequirement(
            vacancy_id="JOB-INVALID",
            position_title="Software Engineer",
            work_location="Jakarta",
            salary_bracket_min=20_000_000,
            salary_bracket_max=15_000_000,
            key_competencies=["Python"],
        )


def test_visual_score_band_stratification():
    """TC-12: Kategori visual band mematuhi batas >=80 (Tinggi), 50-79 (Sedang), <50 (Rendah), None (Belum)."""
    assert CandidateScoreDossier.compute_visual_band(100) == VisualScoreBand.TINGGI
    assert CandidateScoreDossier.compute_visual_band(80) == VisualScoreBand.TINGGI
    assert CandidateScoreDossier.compute_visual_band(79) == VisualScoreBand.SEDANG
    assert CandidateScoreDossier.compute_visual_band(50) == VisualScoreBand.SEDANG
    assert CandidateScoreDossier.compute_visual_band(49) == VisualScoreBand.RENDAH
    assert CandidateScoreDossier.compute_visual_band(0) == VisualScoreBand.RENDAH
    assert CandidateScoreDossier.compute_visual_band(None) == VisualScoreBand.BELUM


def test_canonical_type_aliases():
    """TC-13: Memastikan alias kanonikal terpetakan 100% identik ke kelas inti."""
    assert CandidateForm is CandidateFormSubmission
    assert JobRequirements is JobPositionRequirement
    assert ScoreDossier is CandidateScoreDossier


def test_education_history_major_alias():
    """Memastikan EducationHistory mendukung 'major' dan 'major_field'."""
    edu1 = EducationHistory(
        institution_name="ITB",
        degree_level=EducationLevel.D4_S1,
        major="Informatika",
        gpa=3.8,
        graduation_year=2022,
    )
    assert edu1.major == "Informatika"

    edu2 = EducationHistory(
        institution_name="UI",
        degree_level=EducationLevel.D4_S1,
        major_field="Sistem Informasi",
        gpa=3.7,
        graduation_year=2023,
    )
    assert edu2.major == "Sistem Informasi"


def test_work_experience_duration_auto_calculation():
    """Memastikan WorkExperience dapat menghitung duration_months dari tahun/bulan jika tidak diisi."""
    exp = WorkExperience(
        company_name="PT Teknologi Maju",
        job_title="Software Engineer",
        job_scope_description="Membangun sistem microservices berskala besar.",
        start_year=2021,
        start_month=1,
        end_year=2023,
        end_month=7,
    )
    # (2023 - 2021) * 12 + (7 - 1) = 24 + 6 = 30 bulan
    assert exp.duration_months == 30


# ============================================================================
# 2. TEST CAMPUS TIER RESOLVER & SEMANTIC MATCHING (TC-02, TC-07)
# ============================================================================


# ============================================================================
# 3. TEST 4-DIMENSION SUB-SCORES & ALGORITHMIC PRECISION
# ============================================================================


# ============================================================================
# 4. TEST EXPERIENCED VS FRESH GRADUATE TRACK (TC-03)
# ============================================================================


# ============================================================================
# 5. TEST ETHICAL AI: ZERO AUTO-REJECT & PII QUARANTINE (TC-05, TC-06)
# ============================================================================


# ============================================================================
# 6. TEST MULTI-POSITION PROGRAM EVALUATION (TC-04)
# ============================================================================


