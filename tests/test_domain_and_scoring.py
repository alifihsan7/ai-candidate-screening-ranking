"""
Unit tests for Domain Schemas, Campus Tier Resolver, and 4-Dimension Scoring Engine.
Adheres strictly to SPEC-TIG-2026-RECRUIT-01.
"""

from __future__ import annotations
import pytest
from pydantic import ValidationError

from src.domain.schemas import (
    CandidateFormSubmission,
    CandidatePreference,
    CandidateProjectPortfolio,
    CampusTierConfig,
    CampusTierLevel,
    DimensionWeights,
    EducationHistory,
    EducationLevel,
    JobPositionRequirement,
    LanguageCertification,
    LanguageTestType,
    RecruitmentStage,
    VisualScoreBand,
    WorkExperience,
    WorkModel,
)
from src.domain.campus_matcher import (
    clean_text,
    resolve_campus_tier,
)
from src.domain.evaluator import (
    compute_education_score,
    compute_preference_score,
    compute_skills_score,
    evaluate_candidate,
    evaluate_multi_position,
    quarantine_pii,
)


def test_dimension_weights_sum_to_one():
    """Bobot wajib berjumlah 1.0 (100%)."""
    weights = DimensionWeights(
        weight_skills=0.40,
        weight_experience=0.35,
        weight_education=0.15,
        weight_preference=0.10,
    )
    assert round(weights.weight_skills + weights.weight_experience + weights.weight_education + weights.weight_preference, 2) == 1.0

    with pytest.raises(ValidationError):
        DimensionWeights(
            weight_skills=0.50,
            weight_experience=0.50,
            weight_education=0.10,
            weight_preference=0.10,
        )


def test_campus_matcher_acronym_and_tier_resolution():
    """Resolusi semantik akronim kampus Indonesia ke Tier 1-3."""
    tier_cfg = CampusTierConfig(
        tier_1_institutions=["Universitas Indonesia", "Institut Teknologi Bandung", "Universitas Gadjah Mada"],
        tier_2_institutions=["Universitas Telkom", "Universitas Diponegoro", "Universitas Brawijaya"],
        tier_3_institutions=["Universitas Gunadarma", "Universitas Mercu Buana"],
    )

    # Singkatan UI -> Tier 1
    t1, score1 = resolve_campus_tier("UI", tier_cfg)
    assert t1 == CampusTierLevel.TIER_1
    assert score1 == 100

    # Singkatan ITB -> Tier 1
    t2, score2 = resolve_campus_tier("ITB Bandung", tier_cfg)
    assert t2 == CampusTierLevel.TIER_1
    assert score2 == 100

    # Telkom University / Tel-U -> Tier 2
    t3, score3 = resolve_campus_tier("Tel-U", tier_cfg)
    assert t3 == CampusTierLevel.TIER_2
    assert score3 == 75

    # Kampus luar daftar -> Unlisted (nilai baseline 25)
    t4, score4 = resolve_campus_tier("Institut Teknologi Kalimantan", tier_cfg)
    assert t4 == CampusTierLevel.UNLISTED
    assert score4 == 25

    # Jika tier config kosong -> Neutralized
    empty_cfg = CampusTierConfig()
    t5, score5 = resolve_campus_tier("Universitas Indonesia", empty_cfg)
    assert t5 == CampusTierLevel.NEUTRALIZED
    assert score5 == 0


def test_evaluator_experienced_candidate_high_fit():
    """Evaluasi kandidat berpengalaman dengan kualifikasi kuat (Skor >= 80, Band Tinggi)."""
    req = JobPositionRequirement(
        vacancy_id="JOB-BACKEND-01",
        position_title="Senior Backend Engineer",
        required_education_level=EducationLevel.D4_S1,
        minimum_gpa=3.00,
        recommended_majors=["Teknik Informatika", "Ilmu Komputer", "Sistem Informasi"],
        required_experience_months=36,
        key_competencies=["Go", "Python", "PostgreSQL", "Docker", "REST API", "Microservices"],
        key_qualifications=["Clean Architecture", "Redis", "Kafka"],
        work_location="Jakarta Selatan",
        work_model=WorkModel.HYBRID,
        salary_bracket_min=12_000_000,
        salary_bracket_max=20_000_000,
        campus_tiers=CampusTierConfig(
            tier_1_institutions=["Institut Teknologi Bandung", "Universitas Indonesia"],
            tier_2_institutions=["Universitas Telkom"],
        ),
    )

    candidate = CandidateFormSubmission(
        application_id="APP-001",
        vacancy_id="JOB-BACKEND-01",
        is_fresh_graduate=False,
        educations=[
            EducationHistory(
                institution_name="ITB",
                degree_level=EducationLevel.D4_S1,
                major="Teknik Informatika",
                gpa=3.65,
                graduation_year=2021,
            )
        ],
        experiences=[
            WorkExperience(
                company_name="PT Tech Nusantara",
                job_title="Backend Developer",
                duration_months=42,
                job_scope_description="Mengembangkan microservices REST API dengan Golang, PostgreSQL, Redis, dan Docker.",
            )
        ],
        skills=["Go", "Python", "PostgreSQL", "Docker", "REST API", "Microservices", "Redis", "Git"],
        languages=[
            LanguageCertification(
                test_type=LanguageTestType.TOEFL_ITP,
                score=550.0,
                certificate_year=2023,
            )
        ],
        preference=CandidatePreference(
            expected_salary=16_000_000,
            current_domicile="Jakarta Selatan",
            willing_to_relocate=True,
        ),
    )

    dossier = evaluate_candidate(candidate, req)

    assert dossier.final_score >= 80
    assert dossier.visual_band == VisualScoreBand.TINGGI
    assert len(dossier.kelebihan) >= 1
    assert dossier.sub_scores.score_skills >= 70.0
    assert dossier.sub_scores.score_education >= 80.0


def test_evaluator_fresh_graduate_project_track():
    """Fresh graduate dinilai dari potensi dan portofolio proyek terapan."""
    req = JobPositionRequirement(
        vacancy_id="JOB-JUNIOR-01",
        position_title="Junior Data Analyst",
        required_education_level=EducationLevel.D4_S1,
        minimum_gpa=3.20,
        recommended_majors=["Sains Data", "Statistika", "Informatika"],
        required_experience_months=0,
        key_competencies=["Python", "SQL", "Tableau", "Excel", "Data Visualization"],
        work_location="Bandung",
        work_model=WorkModel.WFO,
        salary_bracket_min=6_000_000,
        salary_bracket_max=9_000_000,
    )

    fresh_cand = CandidateFormSubmission(
        application_id="APP-FG-002",
        vacancy_id="JOB-JUNIOR-01",
        is_fresh_graduate=True,
        educations=[
            EducationHistory(
                institution_name="Universitas Padjadjaran",
                degree_level=EducationLevel.D4_S1,
                major="Statistika",
                gpa=3.75,
                graduation_year=2024,
            )
        ],
        experiences=[],
        portfolios=[
            CandidateProjectPortfolio(
                project_name="Sales Forecasting Dashboard",
                role_description="Menganalisis time-series data penjualan dan membangun interactive dashboard di Tableau.",
                technologies_used=["Python", "SQL", "Tableau", "Pandas"],
            ),
            CandidateProjectPortfolio(
                project_name="Customer Segmentation with RFM",
                role_description="Segmentasi 50.000 pelanggan e-commerce menggunakan clustering Python.",
                technologies_used=["Python", "Scikit-Learn", "SQL"],
            ),
        ],
        skills=["Python", "SQL", "Tableau", "Excel", "Data Visualization", "Pandas"],
        languages=[
            LanguageCertification(
                test_type=LanguageTestType.IELTS,
                score=7.0,
            )
        ],
        preference=CandidatePreference(
            expected_salary=7_500_000,
            current_domicile="Bandung",
            willing_to_relocate=False,
        ),
    )

    dossier = evaluate_candidate(fresh_cand, req)

    # Fresh graduate tidak boleh dipenalti nol pada pengalaman kerja
    assert dossier.sub_scores.score_experience >= 60.0
    assert dossier.final_score >= 70
    assert dossier.visual_band in (VisualScoreBand.TINGGI, VisualScoreBand.SEDANG)


def test_zero_automated_knockout_on_low_score():
    """Kandidat berskor rendah (< 50) tetap berstatus SELEKSI, tidak ada auto-reject."""
    req = JobPositionRequirement(
        vacancy_id="JOB-LEAD-01",
        position_title="Principal Architect",
        required_education_level=EducationLevel.S2,
        minimum_gpa=3.50,
        recommended_majors=["Ilmu Komputer"],
        required_experience_months=96,
        key_competencies=["Distributed Systems", "Kubernetes", "High Throughput"],
        work_location="Jakarta",
        salary_bracket_min=40_000_000,
        salary_bracket_max=60_000_000,
    )

    low_cand = CandidateFormSubmission(
        application_id="APP-LOW-003",
        vacancy_id="JOB-LEAD-01",
        is_fresh_graduate=False,
        educations=[
            EducationHistory(
                institution_name="Akademi Pariwisata",
                degree_level=EducationLevel.D3,
                major="Perhotelan",
                gpa=2.40,
                graduation_year=2023,
            )
        ],
        experiences=[],
        skills=["Microsoft Word"],
        preference=CandidatePreference(
            expected_salary=70_000_000,
            current_domicile="Jayapura",
            willing_to_relocate=False,
        ),
    )

    dossier = evaluate_candidate(low_cand, req)

    assert dossier.final_score < 50
    assert dossier.visual_band == VisualScoreBand.RENDAH
    # Status awal wajib SELEKSI, bukan DITOLAK
    assert dossier.evaluation_stage == RecruitmentStage.SELEKSI
    assert len(dossier.kekurangan) >= 1


def test_anti_bias_pii_quarantine():
    """Atribut terlarang (TTL, umur, gender, agama, nomor telepon, email, medsos) dibersihkan 100%."""
    raw_input = {
        "candidate_id": "CAND-999",
        "full_name": "Budi Santoso",
        "phone_number": "081234567890",
        "email_address": "budi@example.com",
        "birth_date": "1995-08-17",
        "age": 31,
        "gender": "Laki-laki",
        "religion": "Islam",
        "social_media_links": ["https://linkedin.com/in/budi", "https://instagram.com/budi"],
        "skills": ["Python", "SQL"],
        "current_domicile": "Jakarta",
    }

    pii, clean_payload = quarantine_pii(raw_input)

    assert pii.full_name == "Budi Santoso"
    assert pii.phone_number == "081234567890"
    assert pii.gender == "Laki-laki"

    # Verifikasi payload bersih tidak memiliki atribut terlarang
    for forbidden in ["full_name", "phone_number", "email_address", "birth_date", "age", "gender", "religion", "social_media_links"]:
        assert forbidden not in clean_payload

    # Atribut netral tetap ada
    assert clean_payload["skills"] == ["Python", "SQL"]
    assert clean_payload["current_domicile"] == "Jakarta"


def test_multi_position_program_fallback_85_percent():
    """Aturan multi-posisi: Opsi kedua yang tidak dinilai AI mendapat fallback 85% dari skor utama."""
    req_pos1 = JobPositionRequirement(
        vacancy_id="MT-TECH-01",
        position_title="Management Trainee - IT",
        is_program_vacancy=True,
        key_competencies=["Python", "Problem Solving", "Leadership", "SQL"],
        work_location="Jakarta",
        salary_bracket_min=8_000_000,
        salary_bracket_max=12_000_000,
    )
    req_pos2 = JobPositionRequirement(
        vacancy_id="MT-BIZ-02",
        position_title="Management Trainee - Business Strategy",
        is_program_vacancy=True,
        key_competencies=["Market Analysis", "Financial Modeling", "Communication"],
        work_location="Jakarta",
        salary_bracket_min=8_000_000,
        salary_bracket_max=12_000_000,
    )

    candidate = CandidateFormSubmission(
        application_id="APP-MT-099",
        vacancy_id="MT-TECH-01",
        is_fresh_graduate=True,
        educations=[
            EducationHistory(
                institution_name="Universitas Gadjah Mada",
                degree_level=EducationLevel.D4_S1,
                major="Ilmu Komputer",
                gpa=3.80,
                graduation_year=2024,
            )
        ],
        skills=["Python", "SQL", "Problem Solving", "Leadership"],
        preference=CandidatePreference(
            expected_salary=10_000_000,
            current_domicile="Yogyakarta",
            willing_to_relocate=True,
        ),
        priority_choice=1,
    )

    program_dossier = evaluate_multi_position(
        submission=candidate,
        positions=[req_pos1, req_pos2],
        unprocessed_position_ids={"MT-BIZ-02"},  # Opsi 2 disimulasikan un-evaluated oleh AI
    )

    s1 = program_dossier.primary_score
    opt2 = [opt for opt in program_dossier.ranked_options if opt.priority_level == 2][0]

    expected_s2 = round(0.85 * s1)
    assert opt2.score == expected_s2
    assert opt2.is_fallback_score is True
