"""
TIG Recruitment Screening - Vacancy & Candidate Storage Repository
Spesifikasi: docs/spec/01_TIG_RECRUITMENT_SPEC.md
"""

from __future__ import annotations
from typing import Dict, List, Optional
import threading

from src.domain.schemas import (
    CandidateFormSubmission,
    CandidateScoreDossier,
    CampusTierConfig,
    EducationLevel,
    JobPositionRequirement,
    MultiPositionProgramDossier,
    QuarantinedPersonalInfo,
    WorkModel,
)
from src.domain.hr_review import HrReview


def default_vacancies() -> List[JobPositionRequirement]:
    """Lowongan contoh. Dipakai untuk penyimpanan memori dan untuk mengisi database yang masih kosong."""
    # 1. Backend Engineer (Benchmark Sharing Happiness)
    be_vac = JobPositionRequirement(
        vacancy_id="VAC-BE-01",
        position_title="Backend Developer",
        required_education_level=EducationLevel.D4_S1,
        minimum_gpa=3.00,
        recommended_majors=["Teknik Informatika", "Ilmu Komputer", "Sistem Informasi"],
        required_experience_months=24,
        key_competencies=["Golang", "Go", "Python", "PostgreSQL", "Docker", "REST API", "Git"],
        key_qualifications=["Clean Architecture", "Microservices", "Redis", "Unit Testing"],
        work_location="Jakarta Selatan",
        work_model=WorkModel.HYBRID,
        salary_bracket_min=8_000_000,
        salary_bracket_max=15_000_000,
        campus_tiers=CampusTierConfig(
            tier_1_institutions=["Institut Teknologi Bandung", "Universitas Indonesia", "Universitas Gadjah Mada"],
            tier_2_institutions=["Universitas Telkom", "Universitas Diponegoro", "Institut Teknologi Sepuluh Nopember"],
            tier_3_institutions=["Universitas Gunadarma", "Universitas Bina Nusantara"],
        ),
    )

    # 2. Business Analyst (Benchmark Integra Sistem Optima / ISO)
    ba_vac = JobPositionRequirement(
        vacancy_id="VAC-BA-02",
        position_title="Business Analyst",
        required_education_level=EducationLevel.D4_S1,
        minimum_gpa=3.00,
        recommended_majors=["Sistem Informasi", "Teknik Industri", "Manajemen Bisnis", "Ilmu Komputer"],
        required_experience_months=36,
        key_competencies=["BPMN", "BRD", "UAT", "Agile", "Scrum", "SQL", "Product Requirement"],
        key_qualifications=["Software Development Lifecycle", "Jira", "User Story", "Flowchart"],
        work_location="Bandung",
        work_model=WorkModel.WFO,
        salary_bracket_min=9_000_000,
        salary_bracket_max=16_000_000,
        campus_tiers=CampusTierConfig(
            tier_1_institutions=["Institut Teknologi Bandung", "Universitas Indonesia", "Universitas Gadjah Mada"],
            tier_2_institutions=["Universitas Padjadjaran", "Universitas Telkom", "Universitas Katolik Parahyangan"],
        ),
    )

    # 3. Junior Data Analyst (Fresh Graduate Track)
    da_vac = JobPositionRequirement(
        vacancy_id="VAC-JDA-03",
        position_title="Junior Data Analyst",
        required_education_level=EducationLevel.D4_S1,
        minimum_gpa=3.20,
        recommended_majors=["Sains Data", "Statistika", "Matematika", "Teknik Informatika"],
        required_experience_months=0,
        key_competencies=["Python", "SQL", "Tableau", "Pandas", "Excel", "Data Visualization"],
        key_qualifications=["Statistics", "Exploratory Data Analysis", "Problem Solving"],
        work_location="Jakarta",
        work_model=WorkModel.HYBRID,
        salary_bracket_min=6_000_000,
        salary_bracket_max=9_500_000,
        campus_tiers=CampusTierConfig(),  # Netral (tanpa bias kampus)
    )

    # 4. Management Trainee - IT Track (Program Multi-Posisi)
    mt_it = JobPositionRequirement(
        vacancy_id="VAC-MT-IT-04",
        position_title="Management Trainee - Information Technology",
        is_program_vacancy=True,
        program_id="PRG-MT-2026",
        required_education_level=EducationLevel.D4_S1,
        minimum_gpa=3.25,
        recommended_majors=["Teknik Informatika", "Ilmu Komputer", "Sistem Informasi"],
        required_experience_months=0,
        key_competencies=["Python", "SQL", "Problem Solving", "Leadership", "Communication"],
        key_qualifications=["TOEFL 500+", "Analytical Thinking"],
        work_location="Jakarta",
        work_model=WorkModel.WFO,
        salary_bracket_min=8_000_000,
        salary_bracket_max=12_000_000,
        campus_tiers=CampusTierConfig(
            tier_1_institutions=["Universitas Indonesia", "Institut Teknologi Bandung", "Universitas Gadjah Mada"],
            tier_2_institutions=["Institut Teknologi Sepuluh Nopember", "Universitas Airlangga", "Universitas Diponegoro"],
        ),
    )

    # 5. Management Trainee - Commercial & Business (Program Multi-Posisi Opsi 2)
    mt_biz = JobPositionRequirement(
        vacancy_id="VAC-MT-BIZ-05",
        position_title="Management Trainee - Commercial Strategy",
        is_program_vacancy=True,
        program_id="PRG-MT-2026",
        required_education_level=EducationLevel.D4_S1,
        minimum_gpa=3.25,
        recommended_majors=["Manajemen", "Ekonomi", "Teknik Industri", "Komunikasi"],
        required_experience_months=0,
        key_competencies=["Market Research", "Financial Modeling", "Negotiation", "Leadership"],
        key_qualifications=["TOEFL 500+", "Strategic Thinking"],
        work_location="Jakarta",
        work_model=WorkModel.WFO,
        salary_bracket_min=8_000_000,
        salary_bracket_max=12_000_000,
        campus_tiers=CampusTierConfig(
            tier_1_institutions=["Universitas Indonesia", "Institut Teknologi Bandung", "Universitas Gadjah Mada"],
        ),
    )

    return [be_vac, ba_vac, da_vac, mt_it, mt_biz]


class VacancyRepository:
    """Repository penyimpan data lowongan pekerjaan dan matriks kriteria evaluasi."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._vacancies: Dict[str, JobPositionRequirement] = {}
        self._order: Dict[str, int] = {}
        self._seed_default_vacancies()

    def _seed_default_vacancies(self) -> None:
        for order, v in enumerate(default_vacancies()):
            self._vacancies[v.vacancy_id] = v
            self._order[v.vacancy_id] = order

    def _sorted(self, items: List[JobPositionRequirement]) -> List[JobPositionRequirement]:
        return sorted(items, key=lambda v: (self._order.get(v.vacancy_id, 0), v.vacancy_id))

    def list_all(self) -> List[JobPositionRequirement]:
        with self._lock:
            return self._sorted(list(self._vacancies.values()))

    def get_by_id(self, vacancy_id: str) -> Optional[JobPositionRequirement]:
        with self._lock:
            return self._vacancies.get(vacancy_id)

    def list_program_options(self, program_id: str) -> List[JobPositionRequirement]:
        """Opsi posisi satu program, dalam urutan konfigurasi."""
        with self._lock:
            return self._sorted([v for v in self._vacancies.values() if v.program_id == program_id])

    def sort_order(self, vacancy_id: str) -> Optional[int]:
        with self._lock:
            return self._order.get(vacancy_id)

    def save(self, vacancy: JobPositionRequirement, sort_order: Optional[int] = None) -> None:
        with self._lock:
            if sort_order is None:
                sort_order = self._order.get(vacancy.vacancy_id, max(self._order.values(), default=-1) + 1)
            self._vacancies[vacancy.vacancy_id] = vacancy
            self._order[vacancy.vacancy_id] = sort_order

    def delete(self, vacancy_id: str) -> bool:
        with self._lock:
            self._order.pop(vacancy_id, None)
            return self._vacancies.pop(vacancy_id, None) is not None


class DossierRepository:
    """Repository penyimpan berkas hasil evaluasi (Dossier) dan karantina data pribadi (PII)."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._dossiers: Dict[str, CandidateScoreDossier] = {}
        self._multi_dossiers: Dict[str, MultiPositionProgramDossier] = {}
        self._quarantined_pii: Dict[str, QuarantinedPersonalInfo] = {}
        self._submissions: Dict[str, CandidateFormSubmission] = {}
        self._stage_history: List[dict] = []
        self._cv_files: Dict[str, dict] = {}
        self._hr_reviews: Dict[tuple, HrReview] = {}

    def save_pending_cv(self, token: str, applicant_id: int, filename: str, content_type: str, content: bytes) -> None:
        with self._lock:
            self._cv_files[token] = {
                "applicant_id": applicant_id, "application_id": None, "filename": filename,
                "content_type": content_type, "content": content,
            }

    def attach_cv(self, token: str, applicant_id: int, application_id: str) -> bool:
        with self._lock:
            item = self._cv_files.get(token)
            if not item or item["applicant_id"] != applicant_id or item["application_id"] is not None:
                return False
            item["application_id"] = application_id
            return True

    def delete_for_vacancy(self, vacancy_id: str) -> int:
        """Menghapus semua lamaran lowongan ini beserta dossier, data pribadi, riwayat tahap, dan CV-nya."""
        with self._lock:
            ids = {a for a, d in self._dossiers.items() if d.vacancy_id == vacancy_id}
            ids |= {a for a, s in self._submissions.items() if s.vacancy_id == vacancy_id}
            for a in ids:
                self._dossiers.pop(a, None)
                self._multi_dossiers.pop(a, None)
                self._quarantined_pii.pop(a, None)
                self._submissions.pop(a, None)
            self._stage_history = [h for h in self._stage_history if h["application_id"] not in ids]
            self._cv_files = {k: c for k, c in self._cv_files.items() if c["application_id"] not in ids}
            self._hr_reviews = {k: r for k, r in self._hr_reviews.items() if k[0] not in ids}
            return len(ids)

    def _cv_for(self, application_id: str) -> Optional[dict]:
        return next((c for c in self._cv_files.values() if c["application_id"] == application_id), None)

    def get_cv_info(self, application_id: str) -> Optional[dict]:
        with self._lock:
            c = self._cv_for(application_id)
            return {"filename": c["filename"], "content_type": c["content_type"], "size_bytes": len(c["content"])} if c else None

    def get_cv(self, application_id: str) -> Optional[tuple]:
        with self._lock:
            c = self._cv_for(application_id)
            return (c["filename"], c["content_type"], c["content"]) if c else None

    def save_hr_review(self, review: HrReview) -> None:
        with self._lock:
            self._hr_reviews[(review.application_id, review.reviewer)] = review

    def get_hr_review(self, application_id: str, reviewer: str) -> Optional[HrReview]:
        with self._lock:
            return self._hr_reviews.get((application_id, reviewer))

    def list_hr_reviews(self) -> List[HrReview]:
        with self._lock:
            return [self._hr_reviews[k] for k in sorted(self._hr_reviews)]

    def save_dossier(self, dossier: CandidateScoreDossier) -> None:
        with self._lock:
            self._dossiers[dossier.application_id] = dossier

    def get_dossier(self, candidate_id: str) -> Optional[CandidateScoreDossier]:
        with self._lock:
            return self._dossiers.get(candidate_id)

    def list_dossiers_by_vacancy(self, vacancy_id: str) -> List[CandidateScoreDossier]:
        with self._lock:
            return [d for d in self._dossiers.values() if d.vacancy_id == vacancy_id]

    def list_all_dossiers(self) -> List[CandidateScoreDossier]:
        with self._lock:
            # Skor tertinggi di atas; "Belum dinilai" (None) di bawah
            return sorted(
                self._dossiers.values(),
                key=lambda d: (d.final_score is not None, d.final_score or 0),
                reverse=True,
            )

    def save_submission(self, submission: CandidateFormSubmission) -> None:
        """Menyimpan formulir bersih (tanpa PII) untuk penilaian ulang."""
        with self._lock:
            self._submissions[submission.application_id] = submission

    def get_submission(self, application_id: str) -> Optional[CandidateFormSubmission]:
        with self._lock:
            return self._submissions.get(application_id)

    def save_multi_dossier(self, dossier: MultiPositionProgramDossier) -> None:
        with self._lock:
            self._multi_dossiers[dossier.application_id] = dossier

    def get_multi_dossier(self, candidate_id: str) -> Optional[MultiPositionProgramDossier]:
        with self._lock:
            return self._multi_dossiers.get(candidate_id)

    def save_quarantined_pii(self, pii: QuarantinedPersonalInfo) -> None:
        with self._lock:
            self._quarantined_pii[pii.candidate_id] = pii

    def get_quarantined_pii(self, candidate_id: str) -> Optional[QuarantinedPersonalInfo]:
        with self._lock:
            return self._quarantined_pii.get(candidate_id)

    def record_stage_change(
        self,
        application_id: str,
        from_stage: Optional[str],
        to_stage: str,
        note: Optional[str],
        changed_by: Optional[str] = None,
    ) -> None:
        from datetime import datetime, timezone

        with self._lock:
            self._stage_history.append(
                {
                    "application_id": application_id,
                    "from_stage": from_stage,
                    "to_stage": to_stage,
                    "note": note,
                    "changed_at": datetime.now(timezone.utc).isoformat(),
                    "changed_by": changed_by,
                }
            )

    def stage_history(self, application_id: str) -> List[dict]:
        with self._lock:
            return [
                {k: v for k, v in h.items() if k != "application_id"}
                for h in self._stage_history
                if h["application_id"] == application_id
            ]


def _build_storage():
    """PostgreSQL bila DATABASE_URL diisi, selain itu memori (data hilang saat layanan dimulai ulang)."""
    from src.screening.assessment_log import InMemoryAssessmentStore
    from src.storage import postgres

    url = postgres.database_url()
    if not url:
        return None, VacancyRepository(), DossierRepository(), InMemoryAssessmentStore()

    pool = postgres.open_pool(url)
    vacancies = postgres.PostgresVacancyRepository(pool)
    if vacancies.count() == 0:
        for order, vacancy in enumerate(default_vacancies()):
            vacancies.save(vacancy, sort_order=order)
    return (
        pool,
        vacancies,
        postgres.PostgresDossierRepository(pool, postgres.pii_key()),
        postgres.PostgresAssessmentStore(pool),
    )


# db_pool None berarti penyimpanan memori
db_pool, vacancy_repo, dossier_repo, assessment_store = _build_storage()
