"""
TIG Recruitment Screening & Ranking - Domain Layer
Spesifikasi: docs/spec/01_TIG_RECRUITMENT_SPEC.md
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
]
