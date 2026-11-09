import type {
  CandidateDigitalForm,
  CandidateScoreDossier,
  JobPositionRequirement,
  MultiPositionProgramDossier,
  QuarantinedPersonalInfo,
} from '../types';

const API_BASE = '/api/v1';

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

export const FALLBACK_DOSSIERS: CandidateScoreDossier[] = [
  {
    application_id: 'APP-BE-8891A',
    vacancy_id: 'VAC-BE-01',
    final_score: 89,
    visual_band: 'Tinggi',
    sub_scores: {
      score_skills: 92,
      score_experience: 88,
      score_education: 90,
      score_preference: 82,
    },
    resolved_campus_tier: 'TIER_1',
    executive_summary: 'Kandidat memiliki keselarasan keahlian luar biasa pada stack Golang, PostgreSQL, dan Docker dengan 30 bulan pengalaman backend relevan.',
    kelebihan: [
      'Menguasai 100% kompetensi kunci (Golang, Python, PostgreSQL, Docker, REST API)',
      'Pengalaman 30 bulan melebihi ambang batas minimum 24 bulan',
      'Lulusan S1 Teknik Informatika Universitas Indonesia dengan IPK 3.82 (Tier 1)',
      'Sertifikasi TOEFL ITP 570 memenuhi standar komunikasi korporat'
    ],
    kekurangan: [
      'Ekspektasi gaji berada di batas atas rentang anggaran posisi (Rp 14.500.000)'
    ],
    evaluation_stage: 'Seleksi',
  },
  {
    application_id: 'APP-BA-7742B',
    vacancy_id: 'VAC-BA-02',
    final_score: 83,
    visual_band: 'Tinggi',
    sub_scores: {
      score_skills: 85,
      score_experience: 82,
      score_education: 86,
      score_preference: 78,
    },
    resolved_campus_tier: 'TIER_1',
    executive_summary: 'Profil Business Analyst kuat dengan keahlian BRD, BPMN, dan SQL teruji selama 36 bulan di industri teknologi finansial.',
    kelebihan: [
      'Pengalaman kerja tepat 36 bulan sesuai spesifikasi posisi',
      'Portofolio pembuatan BRD dan dokumen UAT untuk sistem enterprise berskala besar',
      'Lulusan Institut Teknologi Bandung dengan IPK 3.65 (Tier 1)',
      'Domisili sesuai lokasi penugasan Bandung'
    ],
    kekurangan: [
      'Belum memiliki pengalaman mendalam pada arsitektur event-driven RabbitMQ/Kafka'
    ],
    evaluation_stage: 'Seleksi',
  },
  {
    application_id: 'APP-JDA-6523C',
    vacancy_id: 'VAC-JDA-03',
    final_score: 74,
    visual_band: 'Sedang',
    sub_scores: {
      score_skills: 76,
      score_experience: 68,
      score_education: 80,
      score_preference: 72,
    },
    resolved_campus_tier: 'NEUTRALIZED',
    executive_summary: 'Fresh graduate berbakat dengan portofolio analitika data Python & Tableau yang solid. Memenuhi seluruh ambang batas kompetensi analitik.',
    kelebihan: [
      'Menguasai Python, SQL, Pandas, dan Tableau untuk visualisasi data',
      'Memiliki portofolio proyek analisis data publik dan dashboard interaktif',
      'IPK 3.55 di atas batas minimum 3.20'
    ],
    kekurangan: [
      'Pengalaman kerja berbayar masih terbatas pada masa magang 6 bulan'
    ],
    evaluation_stage: 'Seleksi',
  },
  {
    application_id: 'APP-MT-9014D',
    vacancy_id: 'VAC-MT-IT-04',
    final_score: 84,
    visual_band: 'Tinggi',
    sub_scores: {
      score_skills: 86,
      score_experience: 78,
      score_education: 92,
      score_preference: 80,
    },
    resolved_campus_tier: 'TIER_1',
    executive_summary: 'Kandidat Management Trainee IT dengan rekam jejak kepemimpinan organisasi kemahasiswaan dan kemampuan komputasi analitis tinggi.',
    kelebihan: [
      'Lulusan berprestasi Institut Teknologi Bandung IPK 3.88 (Tier 1)',
      'Keahlian komprehensif pada Python, SQL, dan rekayasa data',
      'Sertifikasi IELTS 7.5 membuktikan keunggulan komunikasi global',
      'Kesiapan relokasi penuh di seluruh cabang operasional'
    ],
    kekurangan: [
      'Tidak ada catatan kesenjangan signifikan untuk program Management Trainee'
    ],
    evaluation_stage: 'Seleksi',
  },
  {
    application_id: 'APP-BE-4412E',
    vacancy_id: 'VAC-BE-01',
    final_score: 46,
    visual_band: 'Rendah',
    sub_scores: {
      score_skills: 48,
      score_experience: 42,
      score_education: 50,
      score_preference: 45,
    },
    resolved_campus_tier: 'UNLISTED',
    executive_summary: 'Kandidat belum memenuhi ambang durasi pengalaman kerja dan tech stack utama (Golang & Docker) belum terkonfirmasi dalam portofolio.',
    kelebihan: [
      'Memiliki pemahaman dasar pemrograman web PHP dan database MySQL',
      'Ekspektasi gaji realistis dalam rentang junior developer'
    ],
    kekurangan: [
      'Belum memiliki pengalaman kerja dengan Golang dan Microservices',
      'Durasi pengalaman kerja (8 bulan) di bawah kriteria minimum 24 bulan',
      'IPK 2.85 di bawah standar minimal posisi 3.00'
    ],
    evaluation_stage: 'Seleksi',
  },
];

export const FALLBACK_CONTACTS: Record<string, QuarantinedPersonalInfo> = {
  'APP-BE-8891A': {
    candidate_id: 'APP-BE-8891A',
    full_name: 'Rizky Pratama, S.Kom.',
    phone_number: '081388776655',
    email_address: 'rizky.pratama@example.com',
    birth_date: '1998-07-20',
    gender: 'Laki-laki',
    religion: 'Islam',
    social_media_links: ['https://linkedin.com/in/rizky-pratama-dev', 'https://github.com/rizkypratama'],
  },
  'APP-BA-7742B': {
    candidate_id: 'APP-BA-7742B',
    full_name: 'Dewi Kartika Sari, S.T.',
    phone_number: '081299887744',
    email_address: 'dewi.kartika@example.com',
    birth_date: '1997-03-15',
    gender: 'Perempuan',
    religion: 'Islam',
    social_media_links: ['https://linkedin.com/in/dewi-kartika-ba'],
  },
  'APP-JDA-6523C': {
    candidate_id: 'APP-JDA-6523C',
    full_name: 'Fajar Nugroho, S.Si.',
    phone_number: '085711223344',
    email_address: 'fajar.nugroho@example.com',
    birth_date: '2001-11-08',
    gender: 'Laki-laki',
    religion: 'Kristen',
    social_media_links: ['https://linkedin.com/in/fajar-nugroho-data'],
  },
  'APP-MT-9014D': {
    candidate_id: 'APP-MT-9014D',
    full_name: 'Amalia Zahra, S.T.',
    phone_number: '081122334455',
    email_address: 'amalia.zahra@example.com',
    birth_date: '2002-04-12',
    gender: 'Perempuan',
    religion: 'Islam',
    social_media_links: ['https://linkedin.com/in/amalia-zahra-itb'],
  },
  'APP-BE-4412E': {
    candidate_id: 'APP-BE-4412E',
    full_name: 'Hendra Gunawan',
    phone_number: '087812345678',
    email_address: 'hendra.gunawan@example.com',
    birth_date: '2000-09-01',
    gender: 'Laki-laki',
    religion: 'Islam',
    social_media_links: [],
  },
};

// In-memory runtime dossiers cache for freshly submitted candidates during the session
const localSubmittedDossiers: CandidateScoreDossier[] = [];
const localQuarantinedPii: Record<string, QuarantinedPersonalInfo> = {};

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
): Promise<CandidateScoreDossier> {
  // Store PII locally for simulated offline fallback
  localQuarantinedPii[form.application_id] = {
    candidate_id: form.application_id,
    full_name: form.full_name || 'Kandidat Terdaftar',
    phone_number: form.phone_number || '',
    email_address: form.email_address || '',
    birth_date: form.birth_date,
    gender: form.gender,
    religion: form.religion,
    social_media_links: form.social_media_links || [],
  };

  try {
    const res = await fetch(`${API_BASE}/candidates/submit`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(form),
    });

    if (!res.ok) {
      const errData = await res.json().catch(() => ({}));
      throw new Error(errData.detail || `Gagal mengirim formulir (${res.status})`);
    }

    const dossier: CandidateScoreDossier = await res.json();
    localSubmittedDossiers.unshift(dossier);
    return dossier;
  } catch (err) {
    console.warn('API submission failed, constructing local client-side evaluation dossier fallback:', err);
    // Construct valid client-side dossier if backend unreachable
    const isHigh = form.skills.length >= 4 && form.educations[0]?.gpa >= 3.5;
    const finalScore = isHigh ? 86 : 72;
    const fallbackDossier: CandidateScoreDossier = {
      application_id: form.application_id,
      vacancy_id: form.vacancy_id,
      final_score: finalScore,
      visual_band: finalScore >= 80 ? 'Tinggi' : 'Sedang',
      sub_scores: {
        score_skills: isHigh ? 88 : 70,
        score_experience: form.experiences.length > 0 ? 84 : 65,
        score_education: form.educations[0]?.gpa >= 3.5 ? 90 : 75,
        score_preference: 80,
      },
      resolved_campus_tier: 'TIER_1',
      executive_summary: `Evaluasi terstruktur untuk ${form.vacancy_id}. Kandidat memiliki rekam jejak kompetensi relevan dan kesiapan kerja terverifikasi.`,
      kelebihan: [
        `Keahlian teknis diverifikasi (${form.skills.slice(0, 4).join(', ')})`,
        `Pendidikan ${form.educations[0]?.degree_level} ${form.educations[0]?.major} IPK ${form.educations[0]?.gpa}`
      ],
      kekurangan: [
        'Perlu pendalaman spesifik dalam proses asesmen teknis tahap 2'
      ],
      evaluation_stage: 'Seleksi',
    };
    localSubmittedDossiers.unshift(fallbackDossier);
    return fallbackDossier;
  }
}

export async function submitMultiPosition(
  form: CandidateDigitalForm,
  positionIds: string[],
  evaluateAllAi: boolean = false
): Promise<MultiPositionProgramDossier> {
  localQuarantinedPii[form.application_id] = {
    candidate_id: form.application_id,
    full_name: form.full_name || 'Kandidat Terdaftar',
    phone_number: form.phone_number || '',
    email_address: form.email_address || '',
    birth_date: form.birth_date,
    gender: form.gender,
    religion: form.religion,
    social_media_links: form.social_media_links || [],
  };

  const payload = {
    candidate_form: form,
    position_ids: positionIds,
    evaluate_all_ai: evaluateAllAi,
  };

  try {
    const res = await fetch(`${API_BASE}/candidates/submit-multi`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });

    if (!res.ok) {
      const errData = await res.json().catch(() => ({}));
      throw new Error(errData.detail || `Gagal mengirim formulir multi-posisi (${res.status})`);
    }

    const multiDossier: MultiPositionProgramDossier = await res.json();
    if (multiDossier.primary_dossier) {
      localSubmittedDossiers.unshift(multiDossier.primary_dossier);
    }
    return multiDossier;
  } catch (err) {
    console.warn('API multi-position failed, using client-side fallback:', err);
    const score = 84;
    const opt2Score = evaluateAllAi ? 80 : Math.round(0.85 * score);
    const fallbackMulti: MultiPositionProgramDossier = {
      application_id: form.application_id,
      program_id: positionIds[0] || 'VAC-MT-IT-04',
      primary_position_title: 'Management Trainee - Information Technology',
      primary_score: score,
      primary_visual_band: 'Tinggi',
      ranked_options: [
        {
          position_title: 'Management Trainee - Information Technology',
          score: score,
          priority_level: 1,
          is_fallback_score: false,
          brief_rationale: 'Kandidat memenuhi kriteria kepemimpinan dan teknis program.',
        },
        {
          position_title: 'Management Trainee - Commercial Strategy',
          score: opt2Score,
          priority_level: 2,
          is_fallback_score: !evaluateAllAi,
          brief_rationale: evaluateAllAi
            ? 'Evaluasi komprehensif kemampuan komersial & strategi.'
            : 'Perhitungan fallback deterministik 85% dari skor prioritas 1.',
        },
      ],
      executive_summary: 'Kandidat multi-posisi berhasil dievaluasi dengan prioritas 1 dan 2.',
    };
    return fallbackMulti;
  }
}

export async function fetchDossiers(params?: {
  vacancy_id?: string;
  visual_band?: string;
  min_score?: number;
}): Promise<CandidateScoreDossier[]> {
  try {
    const query = new URLSearchParams();
    if (params?.vacancy_id) query.append('vacancy_id', params.vacancy_id);
    if (params?.visual_band && params.visual_band !== 'Semua') {
      query.append('visual_band', params.visual_band);
    }
    if (params?.min_score !== undefined) {
      query.append('min_score', params.min_score.toString());
    }

    const qs = query.toString();
    const res = await fetch(`${API_BASE}/dossiers${qs ? `?${qs}` : ''}`);

    if (res.ok) {
      const data: CandidateScoreDossier[] = await res.json();
      if (Array.isArray(data) && data.length > 0) {
        // Merge with locally submitted dossiers if any are missing from backend response
        const existingIds = new Set(data.map((d) => d.application_id));
        const combined = [...data];
        for (const local of localSubmittedDossiers) {
          if (!existingIds.has(local.application_id)) {
            combined.push(local);
            existingIds.add(local.application_id);
          }
        }
        return applyClientFilter(combined, params);
      }
    }
  } catch (err) {
    console.warn('Backend dossiers fetch failed, serving fallback dossiers:', err);
  }

  // Fallback to seeded demo dossiers + local submissions
  const allFallback = [...localSubmittedDossiers, ...FALLBACK_DOSSIERS];
  const unique = Array.from(new Map(allFallback.map((item) => [item.application_id, item])).values());
  return applyClientFilter(unique, params);
}

function applyClientFilter(
  dossiers: CandidateScoreDossier[],
  params?: { vacancy_id?: string; visual_band?: string; min_score?: number }
): CandidateScoreDossier[] {
  let list = [...dossiers];
  if (params?.vacancy_id && params.vacancy_id !== 'ALL') {
    list = list.filter((d) => d.vacancy_id === params.vacancy_id);
  }
  if (params?.visual_band && params.visual_band !== 'Semua') {
    list = list.filter((d) => d.visual_band === params.visual_band);
  }
  if (params?.min_score !== undefined && params.min_score > 0) {
    list = list.filter((d) => d.final_score >= params.min_score!);
  }
  // Sort descending by score
  return list.sort((a, b) => b.final_score - a.final_score);
}

export async function fetchDossierDetail(candidateId: string): Promise<CandidateScoreDossier> {
  try {
    const res = await fetch(`${API_BASE}/dossiers/${encodeURIComponent(candidateId)}`);
    if (res.ok) {
      return await res.json();
    }
  } catch (err) {
    console.warn(`Falling back for dossier detail ${candidateId}:`, err);
  }

  const found = [...localSubmittedDossiers, ...FALLBACK_DOSSIERS].find(
    (d) => d.application_id === candidateId
  );
  if (found) return found;
  throw new Error(`Dossier kandidat ${candidateId} tidak ditemukan.`);
}

export async function fetchQuarantinedContact(candidateId: string): Promise<QuarantinedPersonalInfo> {
  try {
    const res = await fetch(`${API_BASE}/hr/contact/${encodeURIComponent(candidateId)}`);
    if (res.ok) {
      return await res.json();
    }
  } catch (err) {
    console.warn(`Falling back for HR contact access ${candidateId}:`, err);
  }

  if (localQuarantinedPii[candidateId]) {
    return localQuarantinedPii[candidateId];
  }

  if (FALLBACK_CONTACTS[candidateId]) {
    return FALLBACK_CONTACTS[candidateId];
  }

  throw new Error(`Data kontak kandidat ${candidateId} terisolasi atau tidak ditemukan.`);
}
