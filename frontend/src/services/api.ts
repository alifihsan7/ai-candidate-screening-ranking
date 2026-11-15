import type {
  AdminVacancyView,
  AuthUser,
  VacancyInput,
  VacancySaveResult,
  CandidateDigitalForm,
  CandidateScoreDossier,
  JobPositionRequirement,
  HRContactInfo,
  RecruitmentStage,
  StageHistoryEntry,
  SubmissionReceipt,
} from '../types';

const API_BASE = '/api/v1';

// Galat dengan kode status HTTP, agar layar bisa membedakan "belum masuk" (401)
export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

async function failure(res: Response, fallback: string): Promise<never> {
  const data = await res.json().catch(() => ({}));
  throw new ApiError(typeof data.detail === 'string' ? data.detail : `${fallback} (${res.status})`, res.status);
}

export async function login(username: string, password: string): Promise<AuthUser> {
  const res = await fetch(`${API_BASE}/auth/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ username, password }),
  });
  if (!res.ok) await failure(res, 'Gagal masuk');
  return (await res.json()).user;
}

export async function logout(): Promise<void> {
  await fetch(`${API_BASE}/auth/logout`, { method: 'POST' });
}

export async function fetchMe(): Promise<AuthUser | null> {
  const res = await fetch(`${API_BASE}/auth/me`);
  if (!res.ok) return null;
  return (await res.json()).user;
}

// Default mock vacancies matching repository.py
export const FALLBACK_VACANCIES: JobPositionRequirement[] = [
  {
    vacancy_id: 'VAC-BE-01',
    position_title: 'Backend Developer',
    required_education_level: 'D4/S1',
    minimum_gpa: 3.0,
    recommended_majors: ['Teknik Informatika', 'Ilmu Komputer', 'Sistem Informasi'],
    required_experience_months: 24,
    key_competencies: ['Golang', 'Go', 'Python', 'PostgreSQL', 'Docker', 'REST API', 'Git'],
    key_qualifications: ['Clean Architecture', 'Microservices', 'Redis', 'Unit Testing'],
    work_location: 'Jakarta Selatan',
    work_model: 'HYBRID',
    salary_bracket_min: 8000000,
    salary_bracket_max: 15000000,
    weights: { weight_skills: 0.4, weight_experience: 0.35, weight_education: 0.15, weight_preference: 0.1 },
  },
  {
    vacancy_id: 'VAC-BA-02',
    position_title: 'Business Analyst',
    required_education_level: 'D4/S1',
    minimum_gpa: 3.0,
    recommended_majors: ['Sistem Informasi', 'Teknik Industri', 'Manajemen Bisnis', 'Ilmu Komputer'],
    required_experience_months: 36,
    key_competencies: ['BPMN', 'BRD', 'UAT', 'Agile', 'Scrum', 'SQL', 'Product Requirement'],
    key_qualifications: ['Software Development Lifecycle', 'Jira', 'User Story', 'Flowchart'],
    work_location: 'Bandung',
    work_model: 'WFO',
    salary_bracket_min: 9000000,
    salary_bracket_max: 16000000,
    weights: { weight_skills: 0.4, weight_experience: 0.35, weight_education: 0.15, weight_preference: 0.1 },
  },
  {
    vacancy_id: 'VAC-JDA-03',
    position_title: 'Junior Data Analyst',
    required_education_level: 'D4/S1',
    minimum_gpa: 3.2,
    recommended_majors: ['Sains Data', 'Statistika', 'Matematika', 'Teknik Informatika'],
    required_experience_months: 0,
    key_competencies: ['Python', 'SQL', 'Tableau', 'Pandas', 'Excel', 'Data Visualization'],
    key_qualifications: ['Statistics', 'Exploratory Data Analysis', 'Problem Solving'],
    work_location: 'Jakarta',
    work_model: 'HYBRID',
    salary_bracket_min: 6000000,
    salary_bracket_max: 9500000,
    weights: { weight_skills: 0.4, weight_experience: 0.35, weight_education: 0.15, weight_preference: 0.1 },
  },
  {
    vacancy_id: 'VAC-MT-IT-04',
    position_title: 'Management Trainee - Information Technology',
    is_program_vacancy: true,
    required_education_level: 'D4/S1',
    minimum_gpa: 3.25,
    recommended_majors: ['Teknik Informatika', 'Ilmu Komputer', 'Sistem Informasi'],
    required_experience_months: 0,
    key_competencies: ['Python', 'SQL', 'Problem Solving', 'Leadership', 'Communication'],
    key_qualifications: ['TOEFL 500+', 'Analytical Thinking'],
    work_location: 'Jakarta',
    work_model: 'WFO',
    salary_bracket_min: 8000000,
    salary_bracket_max: 12000000,
    weights: { weight_skills: 0.4, weight_experience: 0.35, weight_education: 0.15, weight_preference: 0.1 },
  },
  {
    vacancy_id: 'VAC-MT-BIZ-05',
    position_title: 'Management Trainee - Commercial Strategy',
    is_program_vacancy: true,
    required_education_level: 'D4/S1',
    minimum_gpa: 3.25,
    recommended_majors: ['Manajemen', 'Ekonomi', 'Teknik Industri', 'Komunikasi'],
    required_experience_months: 0,
    key_competencies: ['Market Research', 'Financial Modeling', 'Negotiation', 'Leadership'],
    key_qualifications: ['TOEFL 500+', 'Strategic Thinking'],
    work_location: 'Jakarta',
    work_model: 'WFO',
    salary_bracket_min: 8000000,
    salary_bracket_max: 12000000,
    weights: { weight_skills: 0.4, weight_experience: 0.35, weight_education: 0.15, weight_preference: 0.1 },
  },
];


export async function fetchVacancies(): Promise<JobPositionRequirement[]> {
  try {
    const res = await fetch(`${API_BASE}/vacancies`);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    return Array.isArray(data) && data.length > 0 ? data : FALLBACK_VACANCIES;
  } catch (err) {
    console.warn('Using fallback vacancies due to API error:', err);
    return FALLBACK_VACANCIES;
  }
}

export async function fetchVacancy(vacancyId: string): Promise<JobPositionRequirement> {
  try {
    const res = await fetch(`${API_BASE}/vacancies/${vacancyId}`);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return await res.json();
  } catch (err) {
    console.warn(`Falling back for vacancy ${vacancyId}:`, err);
    const found = FALLBACK_VACANCIES.find((v) => v.vacancy_id === vacancyId);
    if (found) return found;
    throw err;
  }
}

export async function extractDraftFromFile(
  file: File,
  vacancyId: string = 'VAC-BE-01'
): Promise<{ status: string; message: string; draft_form: CandidateDigitalForm }> {
  const formData = new FormData();
  formData.append('file', file);

  const res = await fetch(`${API_BASE}/extract-draft?vacancy_id=${encodeURIComponent(vacancyId)}`, {
    method: 'POST',
    body: formData,
  });

  if (!res.ok) {
    const errData = await res.json().catch(() => ({}));
    throw new Error(errData.detail || `Gagal mengekstrak berkas (${res.status})`);
  }

  return await res.json();
}

export async function extractDraftFromText(
  rawText: string,
  vacancyId: string = 'VAC-BE-01'
): Promise<{ status: string; message: string; draft_form: CandidateDigitalForm }> {
  const res = await fetch(`${API_BASE}/extract-draft-text`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ raw_text: rawText, vacancy_id: vacancyId }),
  });

  if (!res.ok) {
    const errData = await res.json().catch(() => ({}));
    throw new Error(errData.detail || `Gagal mengekstrak teks (${res.status})`);
  }

  return await res.json();
}

export async function submitCandidate(
  form: CandidateDigitalForm
): Promise<SubmissionReceipt> {
  const res = await fetch(`${API_BASE}/candidates/submit`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(form),
  });

  if (!res.ok) {
    const errData = await res.json().catch(() => ({}));
    throw new Error(errData.detail || `Gagal mengirim formulir (${res.status})`);
  }
  return await res.json();
}

// Rule Bagian 7: kandidat boleh memilih urutan prioritas (0-2 opsi). Kosong
// berarti sistem menetapkan dua posisi dengan skor tertinggi.
export async function submitMultiPosition(
  form: CandidateDigitalForm,
  priorityIds: string[]
): Promise<SubmissionReceipt> {
  const res = await fetch(`${API_BASE}/candidates/submit-multi`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ candidate_form: form, priority_ids: priorityIds }),
  });

  if (!res.ok) {
    const errData = await res.json().catch(() => ({}));
    throw new Error(errData.detail || `Gagal mengirim formulir multi-posisi (${res.status})`);
  }
  return await res.json();
}

// HR hanya melihat lamaran yang benar-benar tersimpan di server; tidak ada
// data contoh pengganti bila daftar kosong atau server gagal.
export async function fetchDossiers(params?: {
  vacancy_id?: string;
  visual_band?: string;
  min_score?: number;
}): Promise<CandidateScoreDossier[]> {
  const query = new URLSearchParams();
  if (params?.vacancy_id && params.vacancy_id !== 'ALL') query.append('vacancy_id', params.vacancy_id);
  if (params?.visual_band && params.visual_band !== 'Semua') {
    query.append('visual_band', params.visual_band);
  }
  if (params?.min_score !== undefined && params.min_score > 0) {
    query.append('min_score', params.min_score.toString());
  }

  const qs = query.toString();
  const res = await fetch(`${API_BASE}/dossiers${qs ? `?${qs}` : ''}`);
  if (!res.ok) await failure(res, 'Gagal memuat daftar kandidat');
  return await res.json();
}

export async function fetchDossierDetail(candidateId: string): Promise<CandidateScoreDossier> {
  const res = await fetch(`${API_BASE}/dossiers/${encodeURIComponent(candidateId)}`);
  if (!res.ok) throw new Error(`Dossier kandidat ${candidateId} tidak ditemukan.`);
  return await res.json();
}

export async function reassessCandidate(candidateId: string): Promise<CandidateScoreDossier> {
  const res = await fetch(`${API_BASE}/dossiers/${encodeURIComponent(candidateId)}/reassess`, {
    method: 'POST',
  });
  if (!res.ok) await failure(res, 'Gagal meminta penilaian ulang');
  return await res.json();
}

export async function updateCandidateStage(
  candidateId: string,
  stage: RecruitmentStage,
  note?: string
): Promise<CandidateScoreDossier> {
  const res = await fetch(`${API_BASE}/dossiers/${encodeURIComponent(candidateId)}/stage`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ stage, note: note?.trim() || null }),
  });
  if (!res.ok) await failure(res, 'Gagal mengubah status kandidat');
  return await res.json();
}

export interface CampusSuggestion {
  id: number;
  name: string;
  aliases: string[];
}

export interface Campus extends CampusSuggestion {
  kode_pt: string | null;
  is_active: boolean;
}

export async function searchCampuses(q: string): Promise<CampusSuggestion[]> {
  const res = await fetch(`${API_BASE}/campuses?q=${encodeURIComponent(q)}`);
  if (!res.ok) return [];
  return await res.json();
}

export async function fetchAdminCampuses(): Promise<Campus[]> {
  const res = await fetch(`${API_BASE}/admin/campuses`);
  if (!res.ok) await failure(res, 'Gagal memuat daftar kampus');
  return await res.json();
}

export async function saveCampus(campus: Omit<Campus, 'id'>, id?: number): Promise<Campus> {
  const res = await fetch(`${API_BASE}/admin/campuses${id ? `/${id}` : ''}`, {
    method: id ? 'PUT' : 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(campus),
  });
  if (!res.ok) await failureWithValidation(res, 'Gagal menyimpan kampus');
  return await res.json();
}

export async function importCampuses(csv: string): Promise<{ added: number; updated: number }> {
  const res = await fetch(`${API_BASE}/admin/campuses/import`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ csv }),
  });
  if (!res.ok) await failureWithValidation(res, 'Gagal mengimpor daftar kampus');
  return await res.json();
}

export async function fetchAdminVacancies(): Promise<AdminVacancyView[]> {
  const res = await fetch(`${API_BASE}/admin/vacancies`);
  if (!res.ok) await failure(res, 'Gagal memuat lowongan');
  return await res.json();
}

async function failureWithValidation(res: Response, fallback: string): Promise<never> {
  const data = await res.json().catch(() => ({}));
  if (Array.isArray(data.detail)) {
    // Galat validasi Pydantic: ambil pesan yang bisa dibaca admin
    const msgs = data.detail.map((d: { msg?: string }) => (d.msg ?? '').replace(/^Value error, /, ''));
    throw new ApiError(msgs.filter(Boolean).join(' ') || fallback, res.status);
  }
  throw new ApiError(typeof data.detail === 'string' ? data.detail : `${fallback} (${res.status})`, res.status);
}

export async function createVacancy(input: VacancyInput): Promise<VacancySaveResult> {
  const res = await fetch(`${API_BASE}/admin/vacancies`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(input),
  });
  if (!res.ok) await failureWithValidation(res, 'Gagal menyimpan lowongan');
  return await res.json();
}

export async function updateVacancy(vacancyId: string, input: VacancyInput): Promise<VacancySaveResult> {
  const res = await fetch(`${API_BASE}/admin/vacancies/${encodeURIComponent(vacancyId)}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(input),
  });
  if (!res.ok) await failureWithValidation(res, 'Gagal menyimpan lowongan');
  return await res.json();
}

export async function reassessAllForVacancy(vacancyId: string): Promise<{ reassessed: number }> {
  const res = await fetch(`${API_BASE}/admin/vacancies/${encodeURIComponent(vacancyId)}/reassess-all`, {
    method: 'POST',
  });
  if (!res.ok) await failure(res, 'Gagal menilai ulang');
  return await res.json();
}

export async function fetchStageHistory(candidateId: string): Promise<StageHistoryEntry[]> {
  const res = await fetch(`${API_BASE}/dossiers/${encodeURIComponent(candidateId)}/history`);
  if (!res.ok) await failure(res, 'Gagal memuat riwayat status');
  return await res.json();
}

export async function fetchQuarantinedContact(candidateId: string): Promise<HRContactInfo> {
  const res = await fetch(`${API_BASE}/hr/contact/${encodeURIComponent(candidateId)}`);
  if (!res.ok) await failure(res, `Data kontak kandidat ${candidateId} tidak dapat dibuka`);
  return await res.json();
}
