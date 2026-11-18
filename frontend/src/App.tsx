import { useState, useEffect, useMemo, useCallback } from 'react';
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
import { PortalLanding } from './components/portal/PortalLanding';
import { ApplicantAuthForm } from './components/applicant/ApplicantAuthForm';
import { ApplicantAccountBar } from './components/applicant/ApplicantAccountBar';
import { MyApplications } from './components/applicant/MyApplications';
import { VacancySelector } from './components/applicant/VacancySelector';
import { CvExtractorDropzone } from './components/applicant/CvExtractorDropzone';
import { ApplicantDigitalForm } from './components/applicant/ApplicantDigitalForm';
import { SubmissionReceiptModal } from './components/applicant/SubmissionReceiptModal';
import { HrLeaderboardFilter } from './components/hr/HrLeaderboardFilter';
import { LeaderboardTable } from './components/hr/LeaderboardTable';
import { DossierModal } from './components/hr/DossierModal';
import {
  Briefcase,
  UploadCloud,
  FileCheck2,
  CheckCircle2,
  AlertCircle,
  ArrowRight,
  ShieldCheck,
} from 'lucide-react';

// Setiap portal punya alamat sendiri; pintu masuk ke keduanya hanya di halaman depan.
const PORTAL_PATHS: Record<Portal, string> = {
  home: '/',
  applicant: '/lamar',
  hr: '/recruiter',
  admin: '/recruiter/lowongan',
};

function portalFromLocation(): Portal {
  const path = window.location.pathname.replace(/\/+$/, '') || '/';
  if (path === PORTAL_PATHS.admin) return 'admin';
  if (path === PORTAL_PATHS.hr) return 'hr';
  // Tautan lama dari portal rekrutmen (/?vacancy=<ID>) tetap membuka portal pelamar
  if (path === PORTAL_PATHS.applicant || new URLSearchParams(window.location.search).has('vacancy')) return 'applicant';
  return 'home';
}

export function App() {
  const [activePortal, setActivePortal] = useState<Portal>(portalFromLocation);

  const navigate = useCallback((portal: Portal) => {
    setActivePortal(portal);
    if (window.location.pathname !== PORTAL_PATHS[portal]) {
      window.history.pushState(null, '', PORTAL_PATHS[portal]);
    }
  }, []);

  // Tombol kembali/maju browser
  useEffect(() => {
    const onPop = () => setActivePortal(portalFromLocation());
    window.addEventListener('popstate', onPop);
    return () => window.removeEventListener('popstate', onPop);
  }, []);
  const [applicantUser, setApplicantUser] = useState<ApplicantUser | null>(null);
  const [applicantView, setApplicantView] = useState<'apply' | 'mine'>('apply');
  const [adminTab, setAdminTab] = useState<'lowongan' | 'kampus'>('lowongan');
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
  const [activeDossierDetail, setActiveDossierDetail] = useState<CandidateScoreDossier | null>(
    null
  );

  const [toast, setToast] = useState<{ type: 'success' | 'error'; message: string } | null>(
    null
  );

  const showToast = (message: string, type: 'success' | 'error' = 'success') => {
    setToast({ message, type });
    setTimeout(() => setToast(null), 3500);
  };

  useEffect(() => {
    const loadInitialData = async () => {
      setIsLoadingVacancies(true);
      try {
        const [vacResult, me] = await Promise.all([
          fetchVacancies().then(
            (list) => ({ list, error: null as string | null }),
            (err: unknown) => ({ list: [], error: err instanceof Error ? err.message : 'Lowongan gagal dimuat.' })
          ),
          fetchMe(),
          fetchApplicantMe().then(setApplicantUser, () => undefined),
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

  const handleSubmitSingle = async (formData: CandidateDigitalForm) => {
    setIsSubmitting(true);
    try {
      const resultDossier = await submitCandidate(formData);
      setSubmissionReceipt(resultDossier);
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

  const handleLoggedIn = async (user: AuthUser) => {
    setHrUser(user);
    await refreshDossiers();
  };

  const handleApplicantSignedIn = (user: ApplicantUser) => {
    setApplicantUser(user);
    setApplicantView('apply');
    showToast('Anda sudah masuk.');
  };

  const handleApplicantLogout = async () => {
    await logoutApplicant();
    setApplicantUser(null);
    setApplicantView('apply');
    // Isian formulir berisi data pribadi; jangan tertinggal untuk orang berikutnya di perangkat yang sama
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
    setActiveDossierDetail(null);
  };

  // HR: selama ada penilaian yang masih berjalan, muat ulang daftar tiap 5 detik
  const hasRunningAssessment = dossiers.some((d) => d.assessment_status === 'menunggu');
  useEffect(() => {
    if (!hrUser || activePortal !== 'hr' || !hasRunningAssessment) return;
    const timer = window.setInterval(async () => {
      try {
        const fresh = await fetchDossiers();
        setDossiers(fresh);
        setActiveDossierDetail((open) =>
          open ? fresh.find((d) => d.application_id === open.application_id) ?? open : open
        );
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
    setActiveDossierDetail(updated);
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

  return (
    <div className="min-h-screen bg-[#F2F5F3] text-[#13221C] flex flex-col font-sans selection:bg-[#1B4938]/15 selection:text-[#13221C]">
      <Navbar
        activePortal={activePortal}
        applicantUser={applicantUser}
        onApplicantLogout={handleApplicantLogout}
        onSelectPortal={(portal) => {
          navigate(portal);
          if (portal === 'hr' && hrUser) refreshDossiers();
        }}
        dossierCount={dossiers.length}
        hrUser={hrUser}
        onLogout={handleLogout}
      />

      {toast && (
        <div className="fixed top-20 right-6 z-50 animate-in fade-in slide-in-from-top-2 duration-150">
          <div
            className={`flex items-center gap-2 px-4 py-2.5 rounded-xl border shadow-tactile-lg text-xs font-semibold ${
              toast.type === 'success'
                ? 'bg-[#EBF6EF] text-[#124B2E] border-[#BBE5CD]'
                : 'bg-[#FCEBEB] text-[#8C1819] border-[#F6C1C1]'
            }`}
          >
            {toast.type === 'success' ? (
              <CheckCircle2 className="w-4 h-4 text-[#1B6C47]" />
            ) : (
              <AlertCircle className="w-4 h-4 text-[#9E2A2B]" />
            )}
            <span>{toast.message}</span>
          </div>
        </div>
      )}

      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-6">
        {activePortal === 'home' ? (
          <PortalLanding onSelect={navigate} />
        ) : isLoadingVacancies ? (
          <div className="flex flex-col items-center justify-center p-16 space-y-3">
            <div className="w-8 h-8 border-2 border-[#1B4938]/20 border-t-[#1B4938] rounded-full animate-spin" />
            <p className="text-xs text-[#385145]">Memuat lowongan...</p>
          </div>
        ) : activePortal === 'applicant' && !applicantUser ? (
          <ApplicantAuthForm onSignedIn={handleApplicantSignedIn} onCancel={() => navigate('home')} />
        ) : activePortal === 'applicant' && applicantView === 'apply' && vacancies.length === 0 ? (
          <div className="p-10 rounded-xl border border-[#D5DFD9] bg-[#FCFDFC] text-center space-y-2">
            <h2 className="text-sm font-bold text-[#13221C]">
              {vacancyLoadError ? 'Lowongan gagal dimuat' : 'Belum ada lowongan yang dibuka'}
            </h2>
            <p className="text-xs text-[#385145]">
              {vacancyLoadError
                ? `${vacancyLoadError} Muat ulang halaman ini beberapa saat lagi.`
                : 'Lowongan baru akan tampil di sini setelah dibuka oleh Recruiter.'}
            </p>
          </div>
        ) : activePortal === 'applicant' && applicantView === 'mine' ? (
          <div className="space-y-5">
            <ApplicantAccountBar view="mine" onChangeView={setApplicantView} />
            <MyApplications
              onSessionExpired={handleApplicantSessionExpired}
              onApply={() => setApplicantView('apply')}
            />
          </div>
        ) : activePortal === 'applicant' ? (
          <div className="space-y-6">
            <ApplicantAccountBar view="apply" onChangeView={setApplicantView} />
            <nav aria-label="Langkah melamar" className="p-2.5 rounded-xl border border-[#D5DFD9] bg-[#FCFDFC] flex flex-wrap items-center gap-1 sm:justify-between text-xs">
              {!openedFromPortal && (
                <>
                  <button
                    type="button"
                    onClick={() => setApplicantStep('select-vacancy')}
                    className={`flex items-center gap-2 px-3 py-1.5 rounded-lg transition-all ${
                      applicantStep === 'select-vacancy'
                        ? 'bg-[#1B4938] text-white font-bold shadow-tactile'
                        : 'text-[#2D4439] hover:text-[#13221C] hover:bg-[#EBF1EE]'
                    }`}
                  >
                    <Briefcase className="w-4 h-4" />
                    <span>Pilih Lowongan</span>
                  </button>

                  <ArrowRight aria-hidden="true" className="hidden sm:block w-4 h-4 text-[#768F83] flex-shrink-0 mx-2" />
                </>
              )}

              <button
                type="button"
                onClick={() => setApplicantStep('extract-cv')}
                className={`flex items-center gap-2 px-3 py-1.5 rounded-lg transition-all ${
                  applicantStep === 'extract-cv'
                    ? 'bg-[#1B4938] text-white font-bold shadow-tactile'
                    : 'text-[#2D4439] hover:text-[#13221C] hover:bg-[#EBF1EE]'
                }`}
              >
                <UploadCloud className="w-4 h-4" />
                <span>1. Unggah CV (opsional)</span>
              </button>

              <ArrowRight aria-hidden="true" className="hidden sm:block w-4 h-4 text-[#768F83] flex-shrink-0 mx-2" />

              <button
                type="button"
                onClick={() => draftForm && setApplicantStep('digital-form')}
                disabled={!draftForm}
                className={`flex items-center gap-2 px-3 py-1.5 rounded-lg transition-all ${
                  applicantStep === 'digital-form'
                    ? 'bg-[#1B4938] text-white font-bold shadow-tactile'
                    : 'text-[#2D4439] disabled:opacity-40 disabled:hover:text-[#2D4439]'
                }`}
              >
                <FileCheck2 className="w-4 h-4" />
                <span>2. Tinjau &amp; Kirim Formulir</span>
              </button>
            </nav>

            {applicantStep === 'select-vacancy' && (
              <div className="space-y-6">
                <VacancySelector
                  vacancies={vacancies}
                  selectedVacancyId={selectedVacancyId}
                  onSelectVacancy={(id) => setSelectedVacancyId(id)}
                />

                <div className="flex justify-end pt-2">
                  <button
                    type="button"
                    onClick={() => setApplicantStep('extract-cv')}
                    className="inline-flex items-center gap-2 px-6 py-2.5 rounded-lg bg-[#1B4938] hover:bg-[#265B46] text-white text-xs font-bold transition-all shadow-tactile"
                  >
                    <span>Lanjut ke Unggah CV ({activeVacancy.position_title})</span>
                    <ArrowRight className="w-4 h-4" />
                  </button>
                </div>
              </div>
            )}

            {applicantStep === 'extract-cv' && (
              <div className="space-y-6">
                <div className="p-3.5 rounded-xl border border-[#BBE5CD] bg-[#EBF6EF] flex items-center justify-between text-xs shadow-tactile-sm">
                  <div className="flex items-center gap-2">
                    <span className="text-[#385145]">Lowongan:</span>
                    <span className="font-bold text-[#124B2E]">{activeVacancy.position_title}</span>
                  </div>
                  {!openedFromPortal && (
                    <button
                      type="button"
                      onClick={() => setApplicantStep('select-vacancy')}
                      className="text-[#1B4938] hover:text-[#265B46] font-semibold underline"
                    >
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
            )}

            {applicantStep === 'digital-form' && draftForm && (
              <ApplicantDigitalForm
                initialData={draftForm}
                vacancy={activeVacancy}
                allVacancies={vacancies}
                onSubmitSingle={handleSubmitSingle}
                onSubmitMulti={handleSubmitMulti}
                onBackToExtract={() => setApplicantStep('extract-cv')}
                isSubmitting={isSubmitting}
              />
            )}
          </div>
        ) : !hrUser ? (
          <HrLoginForm onLoggedIn={handleLoggedIn} />
        ) : activePortal === 'admin' ? (
          <div className="space-y-5">
            <div role="tablist" aria-label="Menu kelola lowongan" className="inline-flex p-1 rounded-xl bg-[#EBF1EE] border border-[#D5DFD9]">
              {(['lowongan', 'kampus'] as const).map((tab) => (
                <button
                  key={tab}
                  type="button"
                  role="tab"
                  aria-selected={adminTab === tab}
                  onClick={() => setAdminTab(tab)}
                  className={`px-3.5 py-1.5 rounded-lg text-xs font-semibold ${
                    adminTab === tab ? 'bg-[#1B4938] text-white' : 'text-[#2D4439]'
                  }`}
                >
                  {tab === 'lowongan' ? 'Lowongan' : 'Daftar Kampus'}
                </button>
              ))}
            </div>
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
        ) : (
          <div className="space-y-6">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-[#D5DFD9] pb-3">
              <div>
                <h1 className="text-xl font-bold text-[#13221C] flex items-center gap-2.5">
                  <ShieldCheck className="w-6 h-6 text-[#1B4938]" />
                  <span>Daftar Kandidat</span>
                </h1>
                <p className="text-xs text-[#385145] mt-0.5">
                  Diurutkan dari skor tertinggi. Tidak ada penolakan otomatis; status kandidat diubah oleh Recruiter.
                </p>
              </div>

            </div>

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
              onOpenDossier={(dos) => setActiveDossierDetail(dos)}
              positionTitles={Object.fromEntries(vacancies.map((v) => [v.vacancy_id, v.position_title]))}
            />
          </div>
        )}
      </main>

      {submissionReceipt && (
        <SubmissionReceiptModal
          receipt={submissionReceipt}
          positionTitle={
            vacancies.find((v) => v.vacancy_id === submissionReceipt.vacancy_id)?.position_title ??
            submissionReceipt.vacancy_id
          }
          onClose={() => setSubmissionReceipt(null)}
        />
      )}

      {activeDossierDetail && (
        <DossierModal
          dossier={activeDossierDetail}
          onClose={() => setActiveDossierDetail(null)}
          onUpdated={handleDossierUpdated}
          positionTitle={vacancies.find((v) => v.vacancy_id === activeDossierDetail.vacancy_id)?.position_title}
        />
      )}

      <footer className="mt-auto border-t border-[#D5DFD9] py-4 bg-[#FCFDFC]">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 text-xs text-[#385145]">
          Rekrutmen TIG. Usia, jenis kelamin, agama, kontak, dan media sosial tidak dipakai dalam penilaian.
        </div>
      </footer>
    </div>
  );
}

export default App;
