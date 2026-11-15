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
  score: number;
  certificate_year?: number | null;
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
  // PII fields (sent to submit endpoint which performs deterministic quarantine)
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
  required_education_level: EducationLevel | string;
  minimum_gpa: number;
  recommended_majors: string[];
  required_experience_months: number;
  key_competencies: string[];
  key_qualifications?: string[];
  work_location: string;
  work_model: WorkModel | string;
  salary_bracket_min: number;
  salary_bracket_max: number;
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
  final_score: number;
  visual_band: VisualScoreBand;
  sub_scores: SubScoreDetail;
  resolved_campus_tier: CampusTierLevel;
  executive_summary: string;
  kelebihan: string[];
  kekurangan: string[];
  evaluation_stage: RecruitmentStage;
}

export interface PositionOptionScore {
  position_title: string;
  score: number;
  priority_level: number;
  is_fallback_score: boolean;
  brief_rationale: string;
}

export interface MultiPositionProgramDossier {
  application_id: string;
  program_id: string;
  primary_position_title: string;
  primary_score: number;
  primary_visual_band: VisualScoreBand;
  ranked_options: PositionOptionScore[];
  option_scores?: PositionOptionScore[];
  primary_dossier?: CandidateScoreDossier | null;
  executive_summary: string;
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

export interface HRContactInfo {
  candidate_id: string;
  full_name: string;
  phone_number: string;
  email_address: string;
  social_media_links?: string[];
}
