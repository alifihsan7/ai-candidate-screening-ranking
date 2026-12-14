export type WorkModel = 'WFO' | 'HYBRID' | 'REMOTE';

export type EducationLevel =
  | 'SMA/SMK'
  | 'D3'
  | 'D4/S1'
  | 'S2'
  | 'S3'
  | 'SEMUA_JENJANG';

export type CampusTierLevel =
  | 'TIER_1'
  | 'TIER_2'
  | 'TIER_3'
  | 'UNLISTED'
  | 'NEUTRALIZED';

export type VisualScoreBand = 'Tinggi' | 'Sedang' | 'Rendah' | 'Belum Dinilai';

export type RecruitmentStage =
  | 'Seleksi'
  | 'Asesmen'
  | 'Interview'
  | 'SPK'
  | 'Ditolak';

export type LanguageTestType =
  | 'TOEFL_ITP'
  | 'TOEFL_IBT'
  | 'IELTS'
  | 'TOEIC'
  | 'OTHER';

export interface LanguageCertification {
  test_type: LanguageTestType | string;
  score: number | null;
  certificate_year?: number | null;
  test_name?: string | null;
  level?: string | null;
}

export interface EducationHistory {
  institution_name: string;
  degree_level: EducationLevel | string;
  major: string;
  gpa: number | null;
  graduation_year: number | null;
}

export interface WorkExperience {
  company_name: string;
  job_title: string;
  duration_months: number | null;
  job_scope_description: string;
  start_year?: number;
  start_month?: number;
  end_year?: number;
  end_month?: number;
  is_current?: boolean;
}

export interface CandidateProjectPortfolio {
  project_name: string;
  role_description: string;
  technologies_used: string[];
  project_url?: string | null;
}

export interface CandidatePreference {
  expected_salary: number | null;
  current_domicile: string;
  willing_to_relocate: boolean;
}

export interface CandidateDigitalForm {
  application_id: string;
  vacancy_id: string;
  // Data diri: server menyimpannya terpisah dan tidak memakainya untuk menilai
  full_name: string;
  email_address: string;
  phone_number: string;
  birth_date?: string;
  gender?: string;
  religion?: string;
  social_media_links?: string[];
  // Qualification fields
  is_fresh_graduate: boolean;
  educations: EducationHistory[];
  experiences: WorkExperience[];
  portfolios: CandidateProjectPortfolio[];
  skills: string[];
  languages: LanguageCertification[];
  preference: CandidatePreference;
  priority_choice?: number | null;
  // Path kolom yang diisi otomatis dari CV (mis. "educations.0.gpa")
  autofilled_fields?: string[];
  // Catatan untuk kandidat dari pembacaan CV (OCR, pengecekan AI)
  autofill_notes?: string[];
  // Kode berkas CV yang diunggah; dikirim kembali bersama formulir agar CV tersimpan di lamaran
  cv_token?: string | null;
}

export interface DimensionWeights {
  weight_skills: number;
  weight_experience: number;
  weight_education: number;
  weight_preference: number;
}

export interface CampusTierConfig {
  tier_1_institutions?: string[];
  tier_2_institutions?: string[];
  tier_3_institutions?: string[];
}

export interface JobPositionRequirement {
  vacancy_id: string;
  position_title: string;
  is_program_vacancy?: boolean;
  program_id?: string | null;
  is_open?: boolean;
  is_archived?: boolean;
  required_education_level: EducationLevel | string;
  minimum_gpa: number;
  recommended_majors: string[];
  required_experience_months: number;
  experience_requirements?: string[];
  key_competencies: string[];
  key_qualifications?: string[];
  work_location: string;
  work_model: WorkModel | string;
  salary_bracket_min: number;
  salary_bracket_max: number;
  // Hanya ada di tampilan Recruiter; endpoint pelamar tidak mengirimnya
  weights?: DimensionWeights;
  campus_tiers?: CampusTierConfig;
}

export interface SubScoreDetail {
  score_skills: number;
  score_experience: number;
  score_education: number;
  score_preference: number;
}

export interface CandidateScoreDossier {
  application_id: string;
  vacancy_id: string;
  // null = "Belum Dinilai" (Rule Bagian 6)
  final_score: number | null;
  visual_band: VisualScoreBand;
  // null bila belum dinilai, atau lowongan program yang dinilai tanpa bobot kriteria
  sub_scores: SubScoreDetail | null;
  resolved_campus_tier: CampusTierLevel;
  executive_summary: string;
  kelebihan: string[];
  kekurangan: string[];
  evaluation_stage: RecruitmentStage;
  scoring_engine?: 'legacy' | 'jev' | string;
  assessment_id?: string | null;
  narrative_source?: string | null;
  program_options?: PositionOptionScore[];
  is_stale?: boolean;
  applied_vacancy_id?: string | null;
  requested_priority_ids?: string[];
  assessment_status?: 'selesai' | 'menunggu' | 'gagal' | string;
  assessment_attempts?: number;
  assessment_error?: string | null;
}

// Yang diterima pelamar setelah mengirim: tanda terima, tanpa skor
export interface SubmissionReceipt {
  application_id: string;
  vacancy_id: string;
  evaluation_stage: RecruitmentStage;
  message: string;
}

export interface StageHistoryEntry {
  from_stage: string | null;
  to_stage: string;
  note: string | null;
  changed_at?: string;
  changed_by?: string | null;
}

export interface PositionOptionScore {
  position_title: string;
  vacancy_id?: string | null;
  score: number;
  priority_level: number | null;
  is_fallback_score: boolean;
  is_auto_priority?: boolean;
  brief_rationale: string;
}

export interface VacancyInput extends Omit<JobPositionRequirement, 'vacancy_id'> {
  vacancy_id: string;
  sort_order: number | null;
}

export interface AdminVacancyView {
  vacancy: JobPositionRequirement;
  sort_order: number | null;
  application_count: number;
  stale_count: number;
}

export interface VacancySaveResult {
  vacancy: JobPositionRequirement;
  warnings: string[];
  marked_stale: number;
}

export interface AuthUser {
  username: string;
  display_name: string;
  role: 'hr';
}

export interface QuarantinedPersonalInfo {
  candidate_id: string;
  full_name: string;
  phone_number: string;
  email_address: string;
  birth_date?: string | null;
  gender?: string | null;
  religion?: string | null;
  social_media_links?: string[];
}

export interface ApplicantUser {
  display_name: string;
}

export interface ApplicantApplication {
  application_id: string;
  position_title: string;
  stage: string;
  status_label: string;
}

export interface TraceDistributionItem {
  label: string;
  probability: number;
}

export interface TraceEntry {
  key: string;
  group: 'akhir' | 'subskor' | 'kampus' | 'persyaratan' | 'faktor' | 'lain';
  label: string;
  kind: 'score' | 'choice' | 'noul';
  percent?: number;
  level_text?: string | null;
  confidence?: number | null;
  distribution?: TraceDistributionItem[];
  choice?: string;
  probability?: number;
  verdict?: string;
}

export interface AssessmentTrace {
  assessment_id: string;
  created_at: string;
  model: string;
  rubric_version: string;
  mode: string;
  entries: TraceEntry[];
}

export interface FormContactData {
  full_name: string;
  phone_number: string;
  email_address: string;
  social_media_links: string[];
  birth_date: string | null;
  gender: string | null;
  religion: string | null;
}

/** Formulir lamaran seperti yang dikirim pelamar, beserta data dirinya. */
export interface ApplicationFormView {
  application_id: string;
  vacancy_id: string;
  is_fresh_graduate: boolean;
  educations: EducationHistory[];
  experiences: WorkExperience[];
  portfolios: CandidateProjectPortfolio[];
  skills: string[];
  languages: LanguageCertification[];
  preference: CandidatePreference;
  priority_choice?: number | null;
  contact: FormContactData | null;
  cv?: StoredCvInfo | null;
}

/** Berkas CV yang tersimpan di sebuah lamaran. */
export interface StoredCvInfo {
  filename: string;
  content_type: string;
  size_bytes: number;
}

// Penilaian manual HR untuk kalibrasi skor
export type HrCategory = 'Tinggi' | 'Sedang' | 'Rendah';

export interface HrReviewInput {
  score: number;
  category: HrCategory;
  interview: boolean;
  level_skills: number | null;
  level_experience: number | null;
  level_education: number | null;
  level_preference: number | null;
  note: string | null;
}

export interface HrReview extends HrReviewInput {
  application_id: string;
  reviewer: string;
  reviewer_name: string;
  updated_at: string;
}

export interface ReviewQueueItem {
  application_id: string;
  vacancy_id: string;
  position_title: string;
  has_cv: boolean;
  my_review: HrReview | null;
  review_count: number;
}

export interface CalibrationRow {
  application_id: string;
  system_score: number;
  system_category: HrCategory;
  hr_score: number;
  hr_category: HrCategory;
  interview: boolean | null;
  review_count: number;
  difference: number;
}

export interface CalibrationSummary {
  pairs: number;
  batas_tinggi: number;
  batas_sedang: number;
  rata_sistem: number | null;
  rata_hr: number | null;
  selisih_rata: number | null;
  selisih_absolut_rata: number | null;
  spearman: number | null;
  kategori_cocok: number;
  tinggi_sistem: number;
  tinggi_hr: number;
  batas_saran: { tinggi: number; sedang: number; cocok: number } | null;
  pemetaan_linear: { a: number; b: number; setara_hr_tinggi: number | null; setara_hr_sedang: number | null } | null;
  peluang_wawancara: number | null;
  jumlah_wawancara_ya?: number;
  jumlah_wawancara_tidak?: number;
}

export interface CalibrationReport {
  vacancy_id: string | null;
  rows: CalibrationRow[];
  not_reviewed: number;
  not_scored: number;
  summary: CalibrationSummary;
}
