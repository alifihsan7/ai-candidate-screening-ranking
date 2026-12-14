import type {
  AdminVacancyView,
  ApplicantApplication,
  ApplicantUser,
  AuthUser,
  VacancyInput,
  VacancySaveResult,
  CandidateDigitalForm,
  ApplicationFormView,
  StoredCvInfo,
  AssessmentTrace,
  CandidateScoreDossier,
  JobPositionRequirement,
  RecruitmentStage,
  StageHistoryEntry,
  SubmissionReceipt,
  CalibrationReport,
  HrReview,
  HrReviewInput,
  ReviewQueueItem,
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


async function applicantAuth(path: string, body: Record<string, string | boolean>, fallback: string): Promise<ApplicantUser> {
  const res = await fetch(`${API_BASE}/applicant/${path}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
  if (!res.ok) await failure(res, fallback);
  return (await res.json()).applicant;
}

export const registerApplicant = (fullName: string, email: string, password: string, consentVersion: string) =>
  applicantAuth(
    'register',
    { full_name: fullName, email, password, consent: true, consent_version: consentVersion },
    'Gagal mendaftar'
  );

export const loginApplicant = (email: string, password: string) =>
  applicantAuth('login', { email, password }, 'Gagal masuk');

export async function logoutApplicant(): Promise<void> {
  await fetch(`${API_BASE}/applicant/logout`, { method: 'POST' });
}

export async function fetchApplicantMe(): Promise<ApplicantUser | null> {
  const res = await fetch(`${API_BASE}/applicant/me`);
  if (!res.ok) return null;
  return (await res.json()).applicant;
}

export async function fetchMyApplications(): Promise<ApplicantApplication[]> {
  const res = await fetch(`${API_BASE}/applicant/applications`);
  if (!res.ok) await failure(res, 'Lamaran gagal dimuat');
  return res.json();
}

export async function fetchVacancies(): Promise<JobPositionRequirement[]> {
  const res = await fetch(`${API_BASE}/vacancies`);
  if (!res.ok) throw new ApiError(`Lowongan gagal dimuat (HTTP ${res.status}).`, res.status);
  const data = await res.json();
  return Array.isArray(data) ? data : [];
}

export async function fetchVacancy(vacancyId: string): Promise<JobPositionRequirement> {
  const res = await fetch(`${API_BASE}/vacancies/${vacancyId}`);
  if (!res.ok) throw new ApiError(`Lowongan ${vacancyId} tidak ditemukan.`, res.status);
  return await res.json();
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

const SUBMISSION_SECTIONS: Record<string, string> = {
  educations: 'Pendidikan',
  experiences: 'Pengalaman',
  portfolios: 'Proyek',
  skills: 'Keahlian',
  languages: 'Bahasa',
  preference: 'Preferensi',
};

/** Galat kirim lamaran. Galat validasi server (422) disebut per bagian formulir, bukan hanya kode HTTP. */
async function submissionFailure(res: Response, fallback: string): Promise<never> {
  const data = await res.json().catch(() => ({}));
  if (Array.isArray(data.detail)) {
    const lines = data.detail.slice(0, 3).map((d: { loc?: (string | number)[]; msg?: string }) => {
      const loc = d.loc ?? [];
      const at = loc.findIndex((part) => typeof part === 'string' && part in SUBMISSION_SECTIONS);
      const section = at >= 0 ? SUBMISSION_SECTIONS[loc[at] as string] : 'Formulir';
      const nth = at >= 0 && typeof loc[at + 1] === 'number' ? ` #${Number(loc[at + 1]) + 1}` : '';
      return `${section}${nth}: ${(d.msg ?? '').replace(/^Value error, /, '')}`;
    });
    throw new ApiError(`${fallback}. ${lines.join('; ')}`, res.status);
  }
  throw new ApiError(typeof data.detail === 'string' ? data.detail : `${fallback} (${res.status})`, res.status);
}

export async function submitCandidate(
  form: CandidateDigitalForm
): Promise<SubmissionReceipt> {
  const res = await fetch(`${API_BASE}/candidates/submit`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(form),
  });

  if (!res.ok) await submissionFailure(res, 'Gagal mengirim formulir');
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

  if (!res.ok) await submissionFailure(res, 'Gagal mengirim formulir multi-posisi');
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

/** Arsipkan (ditutup dan disembunyikan, data tetap ada) atau pulihkan lowongan. */
export async function archiveVacancy(vacancyId: string, archived: boolean): Promise<JobPositionRequirement> {
  const res = await fetch(`${API_BASE}/admin/vacancies/${encodeURIComponent(vacancyId)}/archive`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ archived }),
  });
  if (!res.ok) await failure(res, archived ? 'Gagal mengarsipkan lowongan' : 'Gagal memulihkan lowongan');
  return await res.json();
}

/** Hapus permanen lowongan beserta semua lamarannya. Nama lowongan wajib diketik persis. */
export async function deleteVacancy(
  vacancyId: string,
  confirmTitle: string
): Promise<{ vacancy_id: string; applications_deleted: number }> {
  const res = await fetch(
    `${API_BASE}/admin/vacancies/${encodeURIComponent(vacancyId)}?confirm_title=${encodeURIComponent(confirmTitle)}`,
    { method: 'DELETE' }
  );
  if (!res.ok) await failure(res, 'Gagal menghapus lowongan');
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

export async function fetchAssessmentTrace(candidateId: string): Promise<AssessmentTrace> {
  const res = await fetch(`${API_BASE}/dossiers/${encodeURIComponent(candidateId)}/assessment`);
  if (!res.ok) await failure(res, 'Gagal memuat jejak penilaian');
  return await res.json();
}

/** Formulir lamaran milik pelamar sendiri (hanya baca). */
export async function fetchMyApplicationForm(applicationId: string): Promise<ApplicationFormView> {
  const res = await fetch(`${API_BASE}/applicant/applications/${encodeURIComponent(applicationId)}/form`);
  if (!res.ok) await failure(res, 'Gagal membuka formulir lamaran');
  return await res.json();
}

/**
 * Alamat CV: pelamar untuk lamarannya sendiri, Recruiter untuk semua lamaran.
 * `inline` membuka PDF di tab browser (Lihat CV); tanpa itu berkas diunduh.
 */
export function cvDownloadUrl(mode: 'recruiter' | 'applicant', applicationId: string, inline = false): string {
  const id = encodeURIComponent(applicationId);
  const base = mode === 'applicant' ? `${API_BASE}/applicant/applications/${id}/cv` : `${API_BASE}/dossiers/${id}/cv`;
  return inline ? `${base}?inline=true` : base;
}

/** Nama dan ukuran CV tersimpan, atau null bila lamaran ini tidak punya CV. */
export async function fetchCvInfo(candidateId: string): Promise<StoredCvInfo | null> {
  const res = await fetch(`${API_BASE}/dossiers/${encodeURIComponent(candidateId)}/cv-info`);
  if (!res.ok) await failure(res, 'Gagal memuat info CV');
  return await res.json();
}

export async function fetchApplicationForm(candidateId: string): Promise<ApplicationFormView> {
  const res = await fetch(`${API_BASE}/dossiers/${encodeURIComponent(candidateId)}/form`);
  if (!res.ok) await failure(res, 'Gagal membuka formulir lamaran');
  return await res.json();
}


// Penilaian manual HR (kalibrasi skor)
const vacancyQuery = (vacancyId?: string) =>
  vacancyId && vacancyId !== 'ALL' ? `?vacancy_id=${encodeURIComponent(vacancyId)}` : '';

export async function fetchReviewQueue(vacancyId?: string): Promise<ReviewQueueItem[]> {
  const res = await fetch(`${API_BASE}/hr-reviews/queue${vacancyQuery(vacancyId)}`);
  if (!res.ok) await failure(res, 'Daftar penilaian gagal dimuat');
  return res.json();
}

export async function saveHrReview(candidateId: string, input: HrReviewInput): Promise<HrReview> {
  const res = await fetch(`${API_BASE}/dossiers/${encodeURIComponent(candidateId)}/hr-review`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(input),
  });
  if (!res.ok) await failure(res, 'Penilaian gagal disimpan');
  return res.json();
}

export async function fetchCalibration(vacancyId?: string): Promise<CalibrationReport> {
  const res = await fetch(`${API_BASE}/hr-reviews/calibration${vacancyQuery(vacancyId)}`);
  if (!res.ok) await failure(res, 'Perbandingan skor gagal dimuat');
  return res.json();
}
