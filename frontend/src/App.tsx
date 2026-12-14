import React, { useState, useEffect, useMemo, useCallback } from 'react';
import {
  ApiError,
  fetchMe,
  fetchApplicantMe,
  logoutApplicant,
  fetchVacancies,
  fetchDossiers,
  logout,
  submitCandidate,
  submitMultiPosition,
} from './services/api';
import { HrLoginForm } from './components/hr/HrLoginForm';
import { AdminVacancies } from './components/admin/AdminVacancies';
import { AdminCampuses } from './components/admin/AdminCampuses';
import type {
  ApplicantUser,
  SubmissionReceipt,
  AuthUser,
  CandidateDigitalForm,
  CandidateScoreDossier,
  JobPositionRequirement,
} from './types';
import { Navbar, type Portal } from './components/layout/Navbar';
import { PageBand, type GlowPreset } from './components/layout/PageBand';
import { PortalLanding } from './components/portal/PortalLanding';
import { ApplicantAuthForm } from './components/applicant/ApplicantAuthForm';
import { MyApplications } from './components/applicant/MyApplications';
import { VacancySelector } from './components/applicant/VacancySelector';
import { CvExtractorDropzone } from './components/applicant/CvExtractorDropzone';
import { ApplicantDigitalForm } from './components/applicant/ApplicantDigitalForm';
import { SubmissionReceiptModal } from './components/applicant/SubmissionReceiptModal';
import { HrLeaderboardFilter } from './components/hr/HrLeaderboardFilter';
import { LeaderboardTable } from './components/hr/LeaderboardTable';
import { CandidateDetailPage } from './components/hr/CandidateDetailPage';
import { HrReviewPage, type ReviewTab } from './components/hr/HrReviewPage';
import { VacancyDetail } from './components/applicant/VacancyDetail';
import { saveDraft, loadDraft, clearDraft } from './utils/draftStorage';
import { Briefcase, CheckCircle2, AlertCircle, ArrowLeft, ArrowRight } from 'lucide-react';

// Setiap portal punya alamat sendiri; pintu masuk ke keduanya hanya di halaman depan.
const PORTAL_PATHS: Record<Portal, string> = {
  home: '/',
  applicant: '/lamar',
  hr: '/recruiter',
  admin: '/recruiter/lowongan',
  candidate: '/recruiter/kandidat',
  review: '/recruiter/penilaian',
};

// Tampilan di dalam portal yang juga punya alamat sendiri, supaya refresh tetap di halaman yang sama.
const MINE_PATH = `${PORTAL_PATHS.applicant}/lamaran-saya`;
const CAMPUS_PATH = `${PORTAL_PATHS.admin}/kampus`;
const CALIBRATION_PATH = `${PORTAL_PATHS.review}/perbandingan`;

const currentPath = () => window.location.pathname.replace(/\/+$/, '') || '/';
const applicantViewFromLocation = (): 'apply' | 'mine' => (currentPath() === MINE_PATH ? 'mine' : 'apply');
const adminTabFromLocation = (): 'lowongan' | 'kampus' => (currentPath() === CAMPUS_PATH ? 'kampus' : 'lowongan');
const reviewTabFromLocation = (): ReviewTab => (currentPath() === CALIBRATION_PATH ? 'banding' : 'nilai');

const CANDIDATE_PREFIX = `${PORTAL_PATHS.candidate}/`;
const VACANCY_PREFIX = `${PORTAL_PATHS.applicant}/lowongan/`;

/** ID lamaran dari alamat /recruiter/kandidat/<id>, atau null. */
function candidateIdFromLocation(): string | null {
  const path = window.location.pathname.replace(/\/+$/, '');
  if (!path.startsWith(CANDIDATE_PREFIX)) return null;
  const id = decodeURIComponent(path.slice(CANDIDATE_PREFIX.length));
  return id && !id.includes('/') ? id : null;
}

/** ID lowongan dari alamat /lamar/lowongan/<id>, atau null. */
function vacancyIdFromLocation(): string | null {
  const path = window.location.pathname.replace(/\/+$/, '');
  if (!path.startsWith(VACANCY_PREFIX)) return null;
  const id = decodeURIComponent(path.slice(VACANCY_PREFIX.length));
  return id && !id.includes('/') ? id : null;
}

function portalFromLocation(): Portal {
  const path = window.location.pathname.replace(/\/+$/, '') || '/';
  if (candidateIdFromLocation()) return 'candidate';
  if (vacancyIdFromLocation()) return 'applicant';
  if (path === PORTAL_PATHS.admin || path === CAMPUS_PATH) return 'admin';
  if (path === PORTAL_PATHS.hr) return 'hr';
  if (path === PORTAL_PATHS.review || path === CALIBRATION_PATH) return 'review';
  // Tautan lama dari portal rekrutmen (/?vacancy=<ID>) tetap membuka portal pelamar
  if (path === PORTAL_PATHS.applicant || path === MINE_PATH || new URLSearchParams(window.location.search).has('vacancy')) return 'applicant';
  return 'home';
}

export function App() {
  const [activePortal, setActivePortal] = useState<Portal>(portalFromLocation);

  // Detail kandidat punya alamat sendiri: /recruiter/kandidat/<id>
  const [candidateId, setCandidateId] = useState<string | null>(candidateIdFromLocation);

  // Detail lowongan punya alamat sendiri: /lamar/lowongan/<id>
  const [detailVacancyId, setDetailVacancyId] = useState<string | null>(vacancyIdFromLocation);

  const [applicantView, setApplicantView] = useState<'apply' | 'mine'>(applicantViewFromLocation);
  const [adminTab, setAdminTab] = useState<'lowongan' | 'kampus'>(adminTabFromLocation);
  const [reviewTab, setReviewTab] = useState<ReviewTab>(reviewTabFromLocation);

  const navigate = useCallback((portal: Portal, id?: string) => {
    const target =
      portal === 'candidate' && id
        ? `${CANDIDATE_PREFIX}${encodeURIComponent(id)}`
        : portal === 'applicant' && id
          ? `${VACANCY_PREFIX}${encodeURIComponent(id)}`
          : PORTAL_PATHS[portal];
    setActivePortal(portal);
    setCandidateId(portal === 'candidate' && id ? id : null);
    setDetailVacancyId(portal === 'applicant' && id ? id : null);
    if (portal === 'applicant') setApplicantView('apply');
    if (portal === 'admin') setAdminTab('lowongan');
    if (portal === 'review') setReviewTab('nilai');
    if (window.location.pathname !== target) {
      window.history.pushState(null, '', target);
      window.scrollTo(0, 0);
    }
  }, []);

  const changeApplicantView = useCallback((view: 'apply' | 'mine') => {
    setApplicantView(view);
    setDetailVacancyId(null);
    const target = view === 'mine' ? MINE_PATH : PORTAL_PATHS.applicant;
    if (currentPath() !== target) {
      window.history.pushState(null, '', target);
      window.scrollTo(0, 0);
    }
  }, []);

  const changeAdminTab = useCallback((tab: 'lowongan' | 'kampus') => {
    setAdminTab(tab);
    const target = tab === 'kampus' ? CAMPUS_PATH : PORTAL_PATHS.admin;
    if (currentPath() !== target) window.history.pushState(null, '', target);
  }, []);

  const changeReviewTab = useCallback((tab: ReviewTab) => {
    setReviewTab(tab);
    const target = tab === 'banding' ? CALIBRATION_PATH : PORTAL_PATHS.review;
    if (currentPath() !== target) window.history.pushState(null, '', target);
  }, []);

  // Tombol kembali/maju browser
  useEffect(() => {
    const onPop = () => {
      setActivePortal(portalFromLocation());
      setCandidateId(candidateIdFromLocation());
      setDetailVacancyId(vacancyIdFromLocation());
      setApplicantView(applicantViewFromLocation());
      setAdminTab(adminTabFromLocation());
      setReviewTab(reviewTabFromLocation());
    };
    window.addEventListener('popstate', onPop);
    return () => window.removeEventListener('popstate', onPop);
  }, []);
  const [applicantUser, setApplicantUser] = useState<ApplicantUser | null>(null);
  const [applicantStep, setApplicantStep] = useState<
    'select-vacancy' | 'extract-cv' | 'digital-form'
  >('select-vacancy');

  const [vacancies, setVacancies] = useState<JobPositionRequirement[]>([]);
  const [selectedVacancyId, setSelectedVacancyId] = useState<string>('VAC-BE-01');
  const [isLoadingVacancies, setIsLoadingVacancies] = useState(true);
  const [vacancyLoadError, setVacancyLoadError] = useState<string | null>(null);
  const [openedFromPortal, setOpenedFromPortal] = useState(false);

  const [draftForm, setDraftForm] = useState<CandidateDigitalForm | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [submissionReceipt, setSubmissionReceipt] = useState<SubmissionReceipt | null>(
    null
  );

  // Data HR hanya dimuat setelah HR masuk
  const [hrUser, setHrUser] = useState<AuthUser | null>(null);
  const [dossiers, setDossiers] = useState<CandidateScoreDossier[]>([]);
  const [hrVacancyFilter, setHrVacancyFilter] = useState<string>('ALL');
  const [selectedBand, setSelectedBand] = useState<string>('Semua');
  const [searchQuery, setSearchQuery] = useState<string>('');
  const [minScore, setMinScore] = useState<number>(0);

  const [toast, setToast] = useState<{ type: 'success' | 'error'; message: string } | null>(
    null
  );

  const showToast = (message: string, type: 'success' | 'error' = 'success') => {
    setToast({ message, type });
    setTimeout(() => setToast(null), 3500);
  };

  // Isian formulir yang belum terkirim dipulihkan setelah refresh, hanya untuk pelamar yang sama
  const restoreDraft = (user: ApplicantUser) => {
    if (currentPath() !== PORTAL_PATHS.applicant) return;
    const draft = loadDraft(user.display_name);
    if (!draft) return;
    setDraftForm(draft.form);
    setSelectedVacancyId(draft.vacancy_id);
    setOpenedFromPortal(draft.opened_from_portal);
    setApplicantStep('digital-form');
  };

  useEffect(() => {
    const loadInitialData = async () => {
      setIsLoadingVacancies(true);
      let applicant: ApplicantUser | null = null;
      try {
        const [vacResult, me] = await Promise.all([
          fetchVacancies().then(
            (list) => ({ list, error: null as string | null }),
            (err: unknown) => ({ list: [], error: err instanceof Error ? err.message : 'Lowongan gagal dimuat.' })
          ),
          fetchMe(),
          fetchApplicantMe().then(
            (user) => {
              applicant = user;
              setApplicantUser(user);
            },
            () => undefined
          ),
        ]);
        const vacList = vacResult.list;
        setVacancies(vacList);
        setVacancyLoadError(vacResult.error);
        // Rule Screening Bagian 1 dimulai dari unggah CV; lowongan sudah dipilih
        // di portal rekrutmen dan dibawa lewat tautan ?vacancy=<ID>.
        const linkedId = new URLSearchParams(window.location.search).get('vacancy');
        const linked = linkedId ? vacList.find((v) => v.vacancy_id === linkedId) : undefined;
        if (linked) {
          setSelectedVacancyId(linked.vacancy_id);
          setOpenedFromPortal(true);
          setApplicantStep('extract-cv');
          setActivePortal('applicant');
          window.history.replaceState(null, '', `${PORTAL_PATHS.applicant}?vacancy=${encodeURIComponent(linked.vacancy_id)}`);
        } else if (vacList.length > 0) {
          setSelectedVacancyId(vacList[0].vacancy_id);
        }
        if (applicant) restoreDraft(applicant);
        if (me) {
          setHrUser(me);
          setDossiers(await fetchDossiers());
        }
      } catch (err) {
        console.warn('Initial load error:', err);
      } finally {
        setIsLoadingVacancies(false);
      }
    };
    loadInitialData();
  }, []);

  const activeVacancy = useMemo(() => {
    return (
      vacancies.find((v) => v.vacancy_id === selectedVacancyId) ||
      vacancies[0] || {
        vacancy_id: 'VAC-BE-01',
        position_title: 'Backend Developer',
        required_education_level: 'D4/S1',
        minimum_gpa: 3.0,
        recommended_majors: ['Teknik Informatika'],
        required_experience_months: 24,
        key_competencies: ['Golang', 'PostgreSQL', 'Docker'],
        work_location: 'Jakarta',
        work_model: 'HYBRID',
        salary_bracket_min: 8000000,
        salary_bracket_max: 15000000,
      }
    );
  }, [vacancies, selectedVacancyId]);

  const handleDraftChange = useCallback(
    (form: CandidateDigitalForm) => {
      if (applicantUser) saveDraft({ owner: applicantUser.display_name, vacancy_id: selectedVacancyId, opened_from_portal: openedFromPortal, form });
    },
    [applicantUser, selectedVacancyId, openedFromPortal]
  );

  const handleCvExtracted = (extractedForm: CandidateDigitalForm) => {
    setDraftForm(extractedForm);
    setApplicantStep('digital-form');
    showToast('CV sudah dibaca. Periksa isian formulir sebelum dikirim.');
  };

  const handleSkipToBlankForm = () => {
    const blankDraft: CandidateDigitalForm = {
      application_id: '',
      vacancy_id: selectedVacancyId,
      full_name: '',
      email_address: '',
      phone_number: '',
      is_fresh_graduate: false,
      educations: [
        {
          institution_name: '',
          degree_level: '',
          major: '',
          gpa: null,
          graduation_year: null,
        },
      ],
      experiences: [],
      portfolios: [],
      skills: [],
      languages: [],
      preference: {
        expected_salary: null,
        current_domicile: '',
        willing_to_relocate: true,
      },
    };
    setDraftForm(blankDraft);
    setApplicantStep('digital-form');
  };

  // Setelah lamaran terkirim: kosongkan formulir dan tampilkan "Lamaran Saya"
  const finishApplication = () => {
    clearDraft();
    setDraftForm(null);
    setApplicantStep(openedFromPortal ? 'extract-cv' : 'select-vacancy');
    changeApplicantView('mine');
  };

  const handleSubmitSingle = async (formData: CandidateDigitalForm) => {
    setIsSubmitting(true);
    try {
      const resultDossier = await submitCandidate(formData);
      setSubmissionReceipt(resultDossier);
      finishApplication();
      if (hrUser) await refreshDossiers();
      showToast('Formulir berhasil dikirim.');
    } catch (err: unknown) {
      if (err instanceof ApiError && err.status === 401) return handleApplicantSessionExpired();
      const msg = err instanceof Error ? err.message : 'Gagal mengirim formulir';
      showToast(msg, 'error');
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleSubmitMulti = async (formData: CandidateDigitalForm, priorityIds: string[]) => {
    setIsSubmitting(true);
    try {
      const result = await submitMultiPosition(formData, priorityIds);
      setSubmissionReceipt(result);
      finishApplication();
      if (hrUser) await refreshDossiers();
      showToast('Formulir berhasil dikirim.');
    } catch (err: unknown) {
      if (err instanceof ApiError && err.status === 401) return handleApplicantSessionExpired();
      const msg = err instanceof Error ? err.message : 'Gagal mengirim formulir multi-posisi';
      showToast(msg, 'error');
    } finally {
      setIsSubmitting(false);
    }
  };

  // HR: muat ulang daftar; bila sesi habis, kembali ke layar masuk
  const refreshDossiers = async () => {
    try {
      setDossiers(await fetchDossiers());
    } catch (err: unknown) {
      if (err instanceof ApiError && err.status === 401) {
        setHrUser(null);
        setDossiers([]);
      }
    }
  };

  const handleHrSessionExpired = useCallback(() => {
    setHrUser(null);
    setDossiers([]);
  }, []);

  const handleLoggedIn = async (user: AuthUser) => {
    setHrUser(user);
    await refreshDossiers();
  };

  const handleApplicantSignedIn = (user: ApplicantUser) => {
    setApplicantUser(user);
    // Masuk dari alamat Lamaran Saya tetap membuka Lamaran Saya
    if (currentPath() !== MINE_PATH) changeApplicantView('apply');
    restoreDraft(user);
    showToast('Anda sudah masuk.');
  };

  const handleApplicantLogout = async () => {
    await logoutApplicant();
    setApplicantUser(null);
    changeApplicantView('apply');
    // Isian formulir berisi data pribadi; jangan tertinggal untuk orang berikutnya di perangkat yang sama
    clearDraft();
    setDraftForm(null);
    setApplicantStep(openedFromPortal ? 'extract-cv' : 'select-vacancy');
  };

  // Sesi pelamar habis: minta masuk lagi; isian formulir yang sudah ada tetap disimpan
  const handleApplicantSessionExpired = useCallback(() => {
    setApplicantUser(null);
    showToast('Sesi Anda sudah habis. Masuk lagi untuk melanjutkan; isian formulir tidak hilang.', 'error');
  }, []);

  const handleLogout = async () => {
    await logout();
    setHrUser(null);
    setDossiers([]);
  };

  // HR: selama ada penilaian yang masih berjalan, muat ulang daftar tiap 5 detik
  const hasRunningAssessment = dossiers.some((d) => d.assessment_status === 'menunggu');
  useEffect(() => {
    if (!hrUser || (activePortal !== 'hr' && activePortal !== 'candidate') || !hasRunningAssessment) return;
    const timer = window.setInterval(async () => {
      try {
        const fresh = await fetchDossiers();
        setDossiers(fresh);
      } catch {
        // galat sementara diabaikan; percobaan berikutnya 5 detik lagi
      }
    }, 5000);
    return () => window.clearInterval(timer);
  }, [hrUser, activePortal, hasRunningAssessment]);

  // Perbarui satu kandidat di daftar setelah ubah status atau nilai ulang
  const handleDossierUpdated = (updated: CandidateScoreDossier) => {
    setDossiers((prev) =>
      prev.map((d) => (d.application_id === updated.application_id ? updated : d))
    );
  };

  const filteredDossiers = useMemo(() => {
    return dossiers.filter((d) => {
      // Lowongan: lamaran program tetap muncul di lowongan yang dilamar dan di setiap opsinya
      if (
        hrVacancyFilter !== 'ALL' &&
        d.vacancy_id !== hrVacancyFilter &&
        d.applied_vacancy_id !== hrVacancyFilter &&
        !(d.program_options ?? []).some((o) => o.vacancy_id === hrVacancyFilter)
      ) {
        return false;
      }
      if (selectedBand !== 'Semua' && d.visual_band !== selectedBand) {
        return false;
      }
      if (minScore > 0 && (d.final_score === null || d.final_score < minScore)) {
        return false;
      }
      if (searchQuery.trim()) {
        const q = searchQuery.toLowerCase();
        const matchId = d.application_id.toLowerCase().includes(q);
        const matchVac = d.vacancy_id.toLowerCase().includes(q);
        const matchSummary = d.executive_summary.toLowerCase().includes(q);
        const matchStrengths = d.kelebihan.some((k) => k.toLowerCase().includes(q));
        if (!matchId && !matchVac && !matchSummary && !matchStrengths) {
          return false;
        }
      }
      return true;
    });
  }, [dossiers, hrVacancyFilter, selectedBand, minScore, searchQuery]);


  // Tampilan
  const navbar = (
    <Navbar
      activePortal={activePortal}
      applicantUser={applicantUser}
      onApplicantLogout={handleApplicantLogout}
      applicantView={applicantView}
      onChangeApplicantView={changeApplicantView}
      onSelectPortal={(portal) => {
        navigate(portal);
        if (portal === 'hr' && hrUser) refreshDossiers();
      }}
      dossierCount={dossiers.length}
      hrUser={hrUser}
      onLogout={handleLogout}
    />
  );
  const tone = activePortal === 'applicant' || activePortal === 'home' ? 'applicant' : 'recruiter';

  /** Halaman berpita: judul di pita gelap, kartu putih menumpuk ke pita. */
  const bandPage = (hero: React.ReactNode, body: React.ReactNode, opts: { overlap?: string; glow?: GlowPreset; after?: React.ReactNode } = {}) => (
    <>
      <PageBand
        tone={tone}
        glow={opts.glow ?? (tone === 'applicant' ? 'right' : 'top')}
        header={navbar}
        width={tone === 'recruiter' ? 'wide' : 'normal'}
        bottomSpace="pt-4 sm:pt-8 pb-20 sm:pb-24"
      >
        {hero}
      </PageBand>
      <main
        id="konten"
        className={`relative ${tone === 'recruiter' ? 'max-w-[1280px]' : 'max-w-[1200px]'} w-full mx-auto px-4 sm:px-6 pb-16 flex-1 ${
          opts.overlap ?? '-mt-12 sm:-mt-14'
        }`}
      >
        {body}
      </main>
      {opts.after}
    </>
  );

  const heroTitle = (title: React.ReactNode, text?: React.ReactNode, kicker?: React.ReactNode) => (
    <div className="flex flex-col gap-2.5">
      {kicker && <div className="rv d1 text-[15px] text-blue-200">{kicker}</div>}
      <h1 className="rv d2 m-0 font-display font-extrabold text-[32px] sm:text-[44px] leading-[1.1] tracking-[-0.03em]">{title}</h1>
      {text && <p className="rv d3 m-0 max-w-[680px] text-base sm:text-[17px] leading-relaxed text-slate-300">{text}</p>}
    </div>
  );

  // Langkah melamar: tombol tetap bisa diklik untuk berpindah langkah
  const steps = [
    ...(!openedFromPortal ? [{ id: 'select-vacancy' as const, label: 'Pilih Lowongan', enabled: true }] : []),
    { id: 'extract-cv' as const, label: '1. Unggah CV (opsional)', enabled: true },
    { id: 'digital-form' as const, label: '2. Tinjau & Kirim Formulir', enabled: !!draftForm },
  ];
  const currentStep = steps.findIndex((s) => s.id === applicantStep);
  const stepNav = (
    <nav aria-label="Langkah melamar" className="rv d1">
      <ol className="list-none m-0 p-0 grid gap-3 max-w-[720px]" style={{ gridTemplateColumns: `repeat(${steps.length}, minmax(0, 1fr))` }}>
        {steps.map((s, i) => (
          <li key={s.id} className="flex flex-col gap-2.5 min-w-0">
            <span aria-hidden="true" className="h-1 rounded bg-white/20 overflow-hidden">
              {i <= currentStep && (
                <span key={`${s.id}-${applicantStep}`} className={`block h-full w-full bg-blue-400 ${i === currentStep ? 'grow-x' : ''}`} />
              )}
            </span>
            <button
              type="button"
              onClick={() => s.enabled && setApplicantStep(s.id)}
              disabled={!s.enabled}
              aria-current={i === currentStep ? 'step' : undefined}
              className={`text-left min-h-[44px] -my-2 py-2 rounded-lg text-sm leading-snug transition-colors ${
                i === currentStep ? 'font-semibold text-white' : 'text-blue-200 hover:text-white disabled:opacity-60 disabled:hover:text-blue-200'
              }`}
            >
              {s.label}
            </button>
          </li>
        ))}
      </ol>
    </nav>
  );

  const applicantPage = () => {
    if (applicantView === 'apply' && vacancies.length === 0) {
      return bandPage(
        heroTitle(
          vacancyLoadError ? 'Lowongan gagal dimuat' : 'Belum ada lowongan yang dibuka',
          vacancyLoadError
            ? `${vacancyLoadError} Muat ulang halaman ini beberapa saat lagi.`
            : 'Lowongan baru akan tampil di sini setelah dibuka oleh Recruiter.'
        ),
        <div className="rv d3 card card-raised p-8 text-center text-[15px] text-slate-600">
          Pilih &quot;Lamaran Saya&quot; di atas untuk melihat lamaran yang sudah Anda kirim.
        </div>
      );
    }
    if (applicantView === 'mine') {
      return bandPage(
        heroTitle('Lamaran Saya', 'Tahap lamaran diubah oleh Recruiter, jadi bisa berubah sewaktu-waktu.'),
        <MyApplications onSessionExpired={handleApplicantSessionExpired} onApply={() => changeApplicantView('apply')} />
      );
    }
    if (detailVacancyId) {
      const vac = vacancies.find((v) => v.vacancy_id === detailVacancyId);
      if (!vac) {
        return bandPage(
          heroTitle('Lowongan tidak ditemukan', 'Lowongan ini mungkin sudah ditutup.'),
          <button type="button" onClick={() => navigate('applicant')} className="btn btn-primary">
            Kembali ke daftar lowongan
          </button>
        );
      }
      return bandPage(
        heroTitle(vac.position_title, 'Detail lowongan', null),
        <VacancyDetail
          vacancy={vac}
          onBack={() => navigate('applicant')}
          onApply={() => {
            setSelectedVacancyId(vac.vacancy_id);
            setApplicantStep('extract-cv');
            navigate('applicant');
          }}
        />
      );
    }
    if (applicantStep === 'select-vacancy') {
      return bandPage(
        <div className="flex flex-col gap-7">
          {stepNav}
          <div className="flex flex-wrap items-end justify-between gap-4">
            {heroTitle('Lowongan yang Dibuka', 'Pilih posisi yang ingin kamu lamar.')}
            <span className="rv d3 px-3 py-1.5 rounded-full bg-white/10 border border-white/20 text-sm font-medium">
              {vacancies.length} lowongan
            </span>
          </div>
        </div>,
        <VacancySelector
          vacancies={vacancies}
          selectedVacancyId={selectedVacancyId}
          onSelectVacancy={(id) => setSelectedVacancyId(id)}
          onViewDetail={(id) => navigate('applicant', id)}
        />,
        {
          after: (
            <div className="dock">
              <div className="max-w-[1200px] mx-auto px-4 sm:px-6 py-4 flex flex-wrap items-center justify-between gap-3">
                <span className="text-[15px] text-slate-700 min-w-0">
                  Dipilih: <strong className="text-slate-900">{activeVacancy.position_title}</strong>
                </span>
                <button type="button" onClick={() => setApplicantStep('extract-cv')} className="btn btn-primary w-full sm:w-auto">
                  <span>Lanjut ke Unggah CV ({activeVacancy.position_title})</span>
                  <ArrowRight aria-hidden="true" className="arr w-4 h-4 flex-shrink-0" />
                </button>
              </div>
            </div>
          ),
        }
      );
    }
    if (applicantStep === 'extract-cv') {
      return bandPage(
        <div className="flex flex-col gap-7">
          {stepNav}
          {heroTitle('Unggah CV')}
        </div>,
        <div className="flex flex-col gap-5">
          <div className="rv d2 card card-raised !rounded-2xl px-5 py-4 flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-3 text-[15px]">
              <span aria-hidden="true" className="w-10 h-10 rounded-xl bg-blue-50 text-accent flex items-center justify-center">
                <Briefcase className="w-5 h-5" />
              </span>
              <span className="text-slate-600">Lowongan:</span>
              <span className="font-display font-bold text-lg text-slate-900">{activeVacancy.position_title}</span>
            </div>
            {!openedFromPortal && (
              <button type="button" onClick={() => setApplicantStep('select-vacancy')} className="btn btn-secondary btn-sm">
                Ubah Pilihan
              </button>
            )}
          </div>
          <CvExtractorDropzone
            vacancyId={selectedVacancyId}
            onExtracted={handleCvExtracted}
            onSessionExpired={handleApplicantSessionExpired}
            onSkipToManual={handleSkipToBlankForm}
          />
        </div>
      );
    }
    if (applicantStep === 'digital-form' && draftForm) {
      return bandPage(
        <div className="flex flex-col gap-7">
          {stepNav}
          <div className="flex flex-col gap-4">
            <button
              type="button"
              onClick={() => setApplicantStep('extract-cv')}
              className="rv d1 self-start inline-flex items-center gap-2 min-h-[44px] -my-2 text-[15px] text-blue-200 hover:text-white"
            >
              <ArrowLeft aria-hidden="true" className="w-4 h-4" />
              <span>Kembali ke Unggah CV</span>
            </button>
            {heroTitle(
              'Formulir Lamaran',
              'Periksa dan lengkapi isian di bawah. Yang dinilai adalah isi formulir ini, bukan berkas CV.',
              <span className="inline-flex flex-wrap items-center gap-2">
                <span>Melamar:</span>
                <span className="px-2.5 py-0.5 rounded-full bg-white/10 border border-white/20 font-semibold text-white">
                  {activeVacancy.position_title}
                </span>
              </span>
            )}
          </div>
        </div>,
        <ApplicantDigitalForm
          initialData={draftForm}
          onDraftChange={handleDraftChange}
          vacancy={activeVacancy}
          allVacancies={vacancies}
          onSubmitSingle={handleSubmitSingle}
          onSubmitMulti={handleSubmitMulti}
          onBackToExtract={() => setApplicantStep('extract-cv')}
          isSubmitting={isSubmitting}
        />,
        { overlap: '-mt-10 sm:-mt-12' }
      );
    }
    return null;
  };

  const recruiterPage = () => {
    if (!hrUser) {
      return <HrLoginForm onLoggedIn={handleLoggedIn} onHome={() => navigate('hr')} onSwitchToApplicant={() => navigate('applicant')} />;
    }
    if (activePortal === 'candidate') {
      const dossier = dossiers.find((d) => d.application_id === candidateId);
      if (!dossier) {
        return bandPage(
          heroTitle('Kandidat tidak ditemukan', 'Nomor lamaran ini tidak ada di daftar kandidat.'),
          <div className="rv d3 card card-raised p-8 flex flex-col items-start gap-4">
            <p className="m-0 font-mono text-[15px] text-slate-700">{candidateId}</p>
            <button type="button" onClick={() => navigate('hr')} className="btn btn-primary">
              <ArrowLeft aria-hidden="true" className="w-4 h-4" />
              <span>Kembali ke Daftar Kandidat</span>
            </button>
          </div>
        );
      }
      return (
        <CandidateDetailPage
          key={dossier.application_id}
          dossier={dossier}
          header={navbar}
          onBack={() => navigate('hr')}
          onUpdated={handleDossierUpdated}
          positionTitle={vacancies.find((v) => v.vacancy_id === dossier.vacancy_id)?.position_title}
        />
      );
    }
    if (activePortal === 'review') {
      return bandPage(
        <div className="flex flex-col gap-6">
          {heroTitle(
            'Penilaian HR',
            'Nilai kandidat secara mandiri, lalu bandingkan dengan skor sistem untuk menyesuaikan batas kategori.'
          )}
          <div role="tablist" aria-label="Menu penilaian HR" className="rv d3 seg-nav self-start w-full sm:w-fit">
            {(['nilai', 'banding'] as const).map((tab) => (
              <button
                key={tab}
                type="button"
                role="tab"
                aria-selected={reviewTab === tab}
                onClick={() => changeReviewTab(tab)}
                className="flex-1 sm:flex-none"
              >
                {tab === 'nilai' ? 'Nilai Kandidat' : 'Perbandingan Skor'}
              </button>
            ))}
          </div>
        </div>,
        <HrReviewPage tab={reviewTab} vacancies={vacancies} onUnauthorized={handleHrSessionExpired} />
      );
    }
    if (activePortal === 'admin') {
      return bandPage(
        <div role="tablist" aria-label="Menu kelola lowongan" className="rv d1 seg-nav self-start w-full sm:w-fit">
          {(['lowongan', 'kampus'] as const).map((tab) => (
            <button
              key={tab}
              type="button"
              role="tab"
              aria-selected={adminTab === tab}
              onClick={() => changeAdminTab(tab)}
              className="flex-1 sm:flex-none"
            >
              {tab === 'lowongan' ? 'Lowongan' : 'Daftar Kampus'}
            </button>
          ))}
        </div>,
        <div className="flex flex-col gap-5">
          {adminTab === 'lowongan' ? (
            <AdminVacancies
              onVacanciesChanged={async () => {
                setVacancies(await fetchVacancies());
                await refreshDossiers();
              }}
            />
          ) : (
            <AdminCampuses />
          )}
        </div>
      );
    }
    return bandPage(
      heroTitle(
        'Daftar Kandidat',
        'Diurutkan dari skor tertinggi. Tidak ada penolakan otomatis; status kandidat diubah oleh Recruiter.',
        <span className="text-slate-400">Halo, {hrUser.display_name}</span>
      ),
      <div className="flex flex-col gap-6">
        <HrLeaderboardFilter
          vacancies={vacancies}
          selectedVacancyId={hrVacancyFilter}
          onSelectVacancy={setHrVacancyFilter}
          selectedBand={selectedBand}
          onSelectBand={setSelectedBand}
          searchQuery={searchQuery}
          onSearchChange={setSearchQuery}
          minScore={minScore}
          onMinScoreChange={setMinScore}
          dossiers={dossiers}
        />
        <LeaderboardTable
          dossiers={filteredDossiers}
          onOpenDossier={(dos) => navigate('candidate', dos.application_id)}
          positionTitles={Object.fromEntries(vacancies.map((v) => [v.vacancy_id, v.position_title]))}
        />
      </div>
    );
  };

  let page: React.ReactNode;
  if (activePortal === 'home') {
    page = <PortalLanding onSelect={navigate} openPositions={vacancies.map((v) => v.position_title)} />;
  } else if (isLoadingVacancies) {
    page = bandPage(
      heroTitle('Memuat lowongan...'),
      <div role="status" className="card card-raised p-8 flex flex-col gap-4" aria-busy="true">
        <span className="sr-only">Memuat lowongan...</span>
        {[0, 1, 2].map((i) => (
          <span key={i} className="skeleton h-5" style={{ width: `${80 - i * 15}%` }} />
        ))}
      </div>
    );
  } else if (activePortal === 'applicant' && !applicantUser) {
    page = <ApplicantAuthForm onSignedIn={handleApplicantSignedIn} onCancel={() => navigate('home')} onBrand={() => navigate('applicant')} onSwitchToRecruiter={() => navigate('hr')} />;
  } else if (activePortal === 'applicant') {
    page = applicantPage();
  } else {
    page = recruiterPage();
  }

  return (
    <div className="min-h-screen bg-canvas text-slate-900 flex flex-col font-sans selection:bg-blue-200">
      <a href="#konten" className="sr-only-focusable fixed top-3 left-3 z-[60] btn btn-primary btn-sm">
        Langsung ke isi
      </a>

      {toast && (
        <div className="fixed top-4 sm:top-24 inset-x-4 sm:inset-x-auto sm:right-6 z-[55] flex justify-center sm:justify-end pointer-events-none">
          <div
            role={toast.type === 'error' ? 'alert' : 'status'}
            className={`dialog-panel pointer-events-auto flex items-center gap-2.5 px-4 py-3 rounded-2xl border shadow-tactile-lg text-[15px] font-medium max-w-md ${
              toast.type === 'success' ? 'bg-white text-slate-900 border-emerald-200' : 'bg-white text-red-800 border-red-200'
            }`}
          >
            {toast.type === 'success' ? (
              <CheckCircle2 aria-hidden="true" className="w-5 h-5 text-emerald-600 flex-shrink-0" />
            ) : (
              <AlertCircle aria-hidden="true" className="w-5 h-5 text-red-600 flex-shrink-0" />
            )}
            <span>{toast.message}</span>
          </div>
        </div>
      )}

      {page}

      {submissionReceipt && (
        <SubmissionReceiptModal
          receipt={submissionReceipt}
          positionTitle={
            vacancies.find((v) => v.vacancy_id === submissionReceipt.vacancy_id)?.position_title ?? submissionReceipt.vacancy_id
          }
          onClose={() => setSubmissionReceipt(null)}
        />
      )}


      <footer className="mt-auto bg-white border-t border-slate-200">
        <div className={`${tone === 'recruiter' ? 'max-w-[1280px]' : 'max-w-[1200px]'} mx-auto px-4 sm:px-6 py-6 flex flex-wrap justify-between gap-3 text-sm text-slate-600`}>
          <span>Rekrutmen TIG.</span>
          <span>Usia, jenis kelamin, agama, kontak, dan media sosial tidak dipakai dalam penilaian.</span>
        </div>
      </footer>
    </div>
  );
}

export default App;
