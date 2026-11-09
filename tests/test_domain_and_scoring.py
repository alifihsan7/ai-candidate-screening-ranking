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
from src.domain.campus_matcher import (
    clean_text,
    fuzzy_similarity,
    is_campus_matched,
    resolve_canonical_name,
    resolve_campus_tier,
)
from src.domain.evaluator import (
    CandidateEvaluator,
    compute_education_score,
    compute_experience_score,
    compute_preference_score,
    compute_skills_score,
    evaluate_candidate,
    evaluate_multi_position,
    evaluate_multi_position_program,
    quarantine_pii,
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

def test_campus_matcher_acronym_and_tier_resolution():
    """TC-07: Resolusi semantik akronim kampus Indonesia ke Tier 1-3."""
    tier_cfg = CampusTierConfig(
        tier_1_institutions=["Universitas Indonesia", "Institut Teknologi Bandung", "Universitas Gadjah Mada"],
        tier_2_institutions=["Universitas Telkom", "Universitas Diponegoro", "Universitas Brawijaya"],
        tier_3_institutions=["Universitas Gunadarma", "Universitas Mercu Buana"],
    )

    # Singkatan UI -> Tier 1 (100 poin)
    t1, score1 = resolve_campus_tier("UI", tier_cfg)
    assert t1 == CampusTierLevel.TIER_1
    assert score1 == 100

    # Singkatan ITB Bandung -> Tier 1 (100 poin)
    t2, score2 = resolve_campus_tier("ITB Bandung", tier_cfg)
    assert t2 == CampusTierLevel.TIER_1
    assert score2 == 100

    # ITB Ganesha (lokasi kampus diabaikan secara semantik)
    t_ganesha, score_ganesha = resolve_campus_tier("ITB Ganesha", tier_cfg)
    assert t_ganesha == CampusTierLevel.TIER_1
    assert score_ganesha == 100

    # Telkom University / Tel-U -> Tier 2 (75 poin)
    t3, score3 = resolve_campus_tier("Tel-U", tier_cfg)
    assert t3 == CampusTierLevel.TIER_2
    assert score3 == 75

    # Undip Semarang -> Tier 2 (75 poin)
    t_undip, score_undip = resolve_campus_tier("Undip Semarang", tier_cfg)
    assert t_undip == CampusTierLevel.TIER_2
    assert score_undip == 75

    # Gunadarma / Gundar -> Tier 3 (50 poin)
    t_gunadarma, score_gunadarma = resolve_campus_tier("Gundar", tier_cfg)
    assert t_gunadarma == CampusTierLevel.TIER_3
    assert score_gunadarma == 50

    # Kampus luar daftar -> Unlisted (nilai baseline 25 poin)
    t4, score4 = resolve_campus_tier("Institut Teknologi Kalimantan", tier_cfg)
    assert t4 == CampusTierLevel.UNLISTED
    assert score4 == 25


def test_campus_tier_neutralization_invariants():
    """TC-02: Invarian Netralitas Tier Kampus (Daftar kosong atau lowongan program gabungan)."""
    # 1. Konfigurasi Tier Kosong
    empty_cfg = CampusTierConfig()
    t_empty, score_empty = resolve_campus_tier("Universitas Indonesia", empty_cfg)
    assert t_empty == CampusTierLevel.NEUTRALIZED
    assert score_empty == 0

    # 2. Lowongan Program Gabungan (is_program_vacancy=True)
    active_cfg = CampusTierConfig(tier_1_institutions=["Institut Teknologi Bandung"])
    t_prog, score_prog = resolve_campus_tier("ITB", active_cfg, is_program_vacancy=True)
    assert t_prog == CampusTierLevel.NEUTRALIZED
    assert score_prog == 0


def test_education_score_neutralization_weight_redistribution():
    """TC-02: Pada kondisi netral, bobot kampus dinolkan (beta_campus=0) dan dialokasikan ke deg/gpa/major."""
    edu = EducationHistory(
        institution_name="Institut Teknologi Kalimantan",
        degree_level=EducationLevel.D4_S1,
        major="Informatika",
        gpa=3.80,
        graduation_year=2023,
    )
    req_neutral = JobPositionRequirement(
        vacancy_id="JOB-NEUTRAL",
        position_title="Software Developer",
        required_education_level=EducationLevel.D4_S1,
        minimum_gpa=3.00,
        recommended_majors=["Informatika"],
        work_location="Jakarta",
        salary_bracket_min=8_000_000,
        salary_bracket_max=12_000_000,
        key_competencies=["Python"],
        campus_tiers=CampusTierConfig(),  # Empty tiers -> Netralisasi
    )

    score = compute_education_score(edu, req_neutral, campus_score=0)
    # s3 = 0.30 * 90 (setara S1) + 0.40 * 100 (IPK >= 3.75) + 0.30 * 100 (major persis) + 0.00 * 0
    # = 27 + 40 + 30 = 97.0
    assert score == pytest.approx(97.0, abs=0.1)


# ============================================================================
# 3. TEST 4-DIMENSION SUB-SCORES & ALGORITHMIC PRECISION
# ============================================================================

def test_skills_and_language_piecewise_scoring():
    """TC-11: Pengujian formula piecewise sertifikasi bahasa (TOEFL ITP, IELTS, dll.)."""
    req = JobPositionRequirement(
        vacancy_id="JOB-SKILLS",
        position_title="Software Engineer",
        work_location="Jakarta",
        salary_bracket_min=10_000_000,
        salary_bracket_max=15_000_000,
        key_competencies=["Python", "FastAPI", "PostgreSQL", "Docker"],
        key_qualifications=["Fluent English", "TOEFL minimum 500"],
    )

    # 1. Kandidat dengan kompetensi penuh dan TOEFL target >= 550
    score_top = compute_skills_score(
        candidate_skills=["Python", "FastAPI", "PostgreSQL", "Docker"],
        candidate_languages=[
            LanguageCertification(test_type=LanguageTestType.TOEFL_ITP, score=580.0)
        ],
        position=req,
    )
    # s1 = 0.80 * 100.0 + 0.20 * 100.0 = 100.0
    assert score_top == pytest.approx(100.0, abs=0.5)

    # 2. Kandidat dengan TOEFL di antara min (450) dan target (550)
    score_mid = compute_skills_score(
        candidate_skills=["Python", "FastAPI", "PostgreSQL", "Docker"],
        candidate_languages=[
            LanguageCertification(test_type=LanguageTestType.TOEFL_ITP, score=500.0)
        ],
        position=req,
    )
    # s1_lang = 70 + 30 * (500 - 450) / 100 = 85.0
    # s1 = 0.80 * 100.0 + 0.20 * 85.0 = 80.0 + 17.0 = 97.0
    assert score_mid == pytest.approx(97.0, abs=0.5)

    # 3. Kandidat tanpa sertifikat bahasa pada lowongan yang memerlukan bahasa
    score_nolang = compute_skills_score(
        candidate_skills=["Python", "FastAPI", "PostgreSQL", "Docker"],
        candidate_languages=[],
        position=req,
    )
    # s1_lang = 50.0 (non-mandatory default baseline)
    # s1 = 0.80 * 100.0 + 0.20 * 50.0 = 80.0 + 10.0 = 90.0
    assert score_nolang == pytest.approx(90.0, abs=0.5)


def test_preference_scoring_salary_and_domicile():
    """TC-09 & TC-10: Formula penalti ekspektasi gaji dan keselarasan domisili/model kerja."""
    req_wfo = JobPositionRequirement(
        vacancy_id="JOB-PREF-WFO",
        position_title="Onsite Engineer",
        work_location="Jakarta Selatan",
        work_model=WorkModel.WFO,
        salary_bracket_min=10_000_000,
        salary_bracket_max=15_000_000,
        key_competencies=["Java"],
    )

    # 1. Gaji di bawah/sama dengan batas maksimal, domisili satu kota, siap relokasi
    pref_perfect = CandidatePreference(
        expected_salary=14_000_000,
        current_domicile="Jakarta Selatan",
        willing_to_relocate=True,
    )
    score_perfect = compute_preference_score(pref_perfect, req_wfo)
    assert score_perfect == 100.0

    # 2. Gaji melebihi batas maksimal (18jt vs max 15jt) -> Penalti proporsional
    # over_ratio = (18jt - 15jt) / 15jt = 3/15 = 0.20 -> s4_sal = 100 - 100*0.20 = 80.0
    pref_over_salary = CandidatePreference(
        expected_salary=18_000_000,
        current_domicile="Jakarta Selatan",
        willing_to_relocate=True,
    )
    score_over = compute_preference_score(pref_over_salary, req_wfo)
    # 0.40 * 80.0 + 0.35 * 100.0 + 0.25 * 100.0 = 32 + 35 + 25 = 92.0
    assert score_over == pytest.approx(92.0, abs=0.1)

    # 3. Model Remote: domisili dan relokasi selalu bernilai 100%
    req_remote = JobPositionRequirement(
        vacancy_id="JOB-REMOTE",
        position_title="Remote Go Engineer",
        work_location="Jakarta",
        work_model=WorkModel.REMOTE,
        salary_bracket_min=15_000_000,
        salary_bracket_max=20_000_000,
        key_competencies=["Go"],
    )
    pref_remote = CandidatePreference(
        expected_salary=18_000_000,
        current_domicile="Banda Aceh",
        willing_to_relocate=False,
    )
    score_remote = compute_preference_score(pref_remote, req_remote)
    assert score_remote == 100.0


# ============================================================================
# 4. TEST EXPERIENCED VS FRESH GRADUATE TRACK (TC-03)
# ============================================================================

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
    assert dossier.resolved_campus_tier == CampusTierLevel.TIER_1


def test_evaluator_fresh_graduate_project_track():
    """TC-03: Fresh graduate dinilai dari potensi dan portofolio proyek terapan tanpa penalti 0 durasi kerja."""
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
                project_url="https://github.com/fresh/sales-dashboard",
            ),
            CandidateProjectPortfolio(
                project_name="Customer Segmentation with RFM",
                role_description="Lead analis dalam segmentasi 50.000 pelanggan e-commerce menggunakan clustering Python.",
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


# ============================================================================
# 5. TEST ETHICAL AI: ZERO AUTO-REJECT & PII QUARANTINE (TC-05, TC-06)
# ============================================================================

def test_zero_automated_knockout_on_low_score():
    """TC-06: Zero Auto-Reject Invariant: Kandidat skor rendah (< 50) tetap SELEKSI, dilarang auto-DITOLAK."""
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
    """TC-05: PII Isolation Gate memisahkan 100% atribut terlarang dari payload penalaran AI."""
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
    assert pii.religion == "Islam"

    # Verifikasi payload bersih tidak memiliki atribut terlarang
    for forbidden in ["full_name", "phone_number", "email_address", "birth_date", "age", "gender", "religion", "social_media_links"]:
        assert forbidden not in clean_payload

    # Atribut netral tetap ada
    assert clean_payload["skills"] == ["Python", "SQL"]
    assert clean_payload["current_domicile"] == "Jakarta"


# ============================================================================
# 6. TEST MULTI-POSITION PROGRAM EVALUATION (TC-04)
# ============================================================================

def test_multi_position_program_fallback_85_percent():
    """TC-04: Aturan multi-posisi: Opsi kedua yang tidak dinilai AI mendapat fallback 85% dari skor utama."""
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
    assert "[FALLBACK_85_PERCENT]" in opt2.brief_rationale


def test_candidate_evaluator_class_and_program_wrapper():
    """TC-13: Pengujian CandidateEvaluator class wrapper dan adapter evaluate_multi_position_program."""
    req_pos1 = JobPositionRequirement(
        vacancy_id="PROG-01",
        position_title="Core Track",
        is_program_vacancy=True,
        key_competencies=["Python"],
        work_location="Jakarta",
        salary_bracket_min=8_000_000,
        salary_bracket_max=12_000_000,
    )
    req_pos2 = JobPositionRequirement(
        vacancy_id="PROG-02",
        position_title="Ops Track",
        is_program_vacancy=True,
        key_competencies=["Linux"],
        work_location="Jakarta",
        salary_bracket_min=8_000_000,
        salary_bracket_max=12_000_000,
    )

    candidate = CandidateFormSubmission(
        application_id="APP-WRAPPER-1",
        vacancy_id="PROG-01",
        is_fresh_graduate=True,
        educations=[
            EducationHistory(
                institution_name="ITB",
                degree_level=EducationLevel.D4_S1,
                major="Informatika",
                gpa=3.7,
                graduation_year=2023,
            )
        ],
        skills=["Python", "Linux"],
        preference=CandidatePreference(
            expected_salary=9_000_000,
            current_domicile="Jakarta",
            willing_to_relocate=True,
        ),
    )

    # 1. CandidateEvaluator.evaluate
    dossier = CandidateEvaluator.evaluate(candidate, req_pos1)
    assert dossier.final_score > 0

    # 2. CandidateEvaluator.evaluate_program dengan evaluate_all_ai=False (fallback 85%)
    prog_dossier = CandidateEvaluator.evaluate_program(
        candidate=candidate,
        options=[(req_pos1, 1), (req_pos2, 2)],
        evaluate_all_ai=False,
    )
    assert prog_dossier.primary_dossier is not None
    assert len(prog_dossier.option_scores) == 2
    assert prog_dossier.option_scores[1].is_fallback_score is True
    assert prog_dossier.option_scores[1].score == round(0.85 * prog_dossier.primary_score)
