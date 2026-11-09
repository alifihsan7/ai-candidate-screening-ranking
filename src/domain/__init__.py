"""
TIG Recruitment Screening & Ranking - Domain Layer
RFC Reference: SPEC-TIG-2026-RECRUIT-01
Doktrin: Anti-Slop, High-Performance, Deterministic Scoring, Zero Auto-Reject
"""

from .schemas import (
    WorkModel,
    EducationLevel,
    CampusTierLevel,
    VisualScoreBand,
    RecruitmentStage,
    LanguageTestType,
    LanguageCertification,
    EducationHistory,
    WorkExperience,
    CandidateProjectPortfolio,
    CandidatePreference,
    QuarantinedPersonalInfo,
    HRContactInfo,
    CandidateFormSubmission,
    DimensionWeights,
    CampusTierConfig,
    JobPositionRequirement,
    SubScoreDetail,
    CandidateScoreDossier,
    PositionOptionScore,
    MultiPositionProgramDossier,
    # Canonical Aliases
    CandidateForm,
    JobRequirements,
    ScoreDossier,
)

from .campus_matcher import (
    clean_text,
    resolve_canonical_name,
    fuzzy_similarity,
    is_campus_matched,
    resolve_campus_tier,
)

from .evaluator import (
    CandidateEvaluator,
    evaluate_candidate,
    evaluate_multi_position,
    evaluate_multi_position_program,
    quarantine_pii,
    compute_skills_score,
    compute_experience_score,
    compute_education_score,
    compute_preference_score,
)

__all__ = [
    # Schemas & Enums
    "WorkModel",
    "EducationLevel",
    "CampusTierLevel",
    "VisualScoreBand",
    "RecruitmentStage",
    "LanguageTestType",
    "LanguageCertification",
    "EducationHistory",
    "WorkExperience",
    "CandidateProjectPortfolio",
    "CandidatePreference",
    "QuarantinedPersonalInfo",
    "HRContactInfo",
    "CandidateFormSubmission",
    "DimensionWeights",
    "CampusTierConfig",
    "JobPositionRequirement",
    "SubScoreDetail",
    "CandidateScoreDossier",
    "PositionOptionScore",
    "MultiPositionProgramDossier",
    "CandidateForm",
    "JobRequirements",
    "ScoreDossier",
    # Campus Matcher
    "clean_text",
    "resolve_canonical_name",
    "fuzzy_similarity",
    "is_campus_matched",
    "resolve_campus_tier",
    # Evaluator Engine
    "CandidateEvaluator",
    "evaluate_candidate",
    "evaluate_multi_position",
    "evaluate_multi_position_program",
    "quarantine_pii",
    "compute_skills_score",
    "compute_experience_score",
    "compute_education_score",
    "compute_preference_score",
]
