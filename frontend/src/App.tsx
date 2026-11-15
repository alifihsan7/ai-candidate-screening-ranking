import { useState, useEffect, useMemo } from 'react';
import {
  ApiError,
  fetchMe,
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
  SubmissionReceipt,
  AuthUser,
  CandidateDigitalForm,
  CandidateScoreDossier,
  JobPositionRequirement,
} from './types';
import { Navbar } from './components/layout/Navbar';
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

export function App() {
  // Navigation & View State
  const [activePortal, setActivePortal] = useState<'applicant' | 'hr' | 'admin'>('applicant');
  const [adminTab, setAdminTab] = useState<'lowongan' | 'kampus'>('lowongan');
  const [applicantStep, setApplicantStep] = useState<
    'select-vacancy' | 'extract-cv' | 'digital-form'
  >('select-vacancy');

  // Vacancies
  const [vacancies, setVacancies] = useState<JobPositionRequirement[]>([]);
  const [selectedVacancyId, setSelectedVacancyId] = useState<string>('VAC-BE-01');
  const [isLoadingVacancies, setIsLoadingVacancies] = useState(true);
  const [openedFromPortal, setOpenedFromPortal] = useState(false);

  // Applicant Form State
  const [draftForm, setDraftForm] = useState<CandidateDigitalForm | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [submissionReceipt, setSubmissionReceipt] = useState<SubmissionReceipt | null>(
    null
  );

  // HR Leaderboard State (hanya dimuat setelah HR masuk)
  const [hrUser, setHrUser] = useState<AuthUser | null>(null);
  const [dossiers, setDossiers] = useState<CandidateScoreDossier[]>([]);
  const [hrVacancyFilter, setHrVacancyFilter] = useState<string>('ALL');
  const [selectedBand, setSelectedBand] = useState<string>('Semua');
  const [searchQuery, setSearchQuery] = useState<string>('');
  const [minScore, setMinScore] = useState<number>(0);
  const [activeDossierDetail, setActiveDossierDetail] = useState<CandidateScoreDossier | null>(
    null
  );

  // Toast Feedback
  const [toast, setToast] = useState<{ type: 'success' | 'error'; message: string } | null>(
    null
  );

  const showToast = (message: string, type: 'success' | 'error' = 'success') => {
    setToast({ message, type });
    setTimeout(() => setToast(null), 3500);
  };

  // Initial Data Fetching
  useEffect(() => {
    const loadInitialData = async () => {
      setIsLoadingVacancies(true);
      try {
        const [vacList, me] = await Promise.all([fetchVacancies(), fetchMe()]);
        setVacancies(vacList);
        // Rule Screening Bagian 1 dimulai dari unggah CV; lowongan sudah dipilih
        // di portal rekrutmen dan dibawa lewat tautan ?vacancy=<ID>.
        const linkedId = new URLSearchParams(window.location.search).get('vacancy');
        const linked = linkedId ? vacList.find((v) => v.vacancy_id === linkedId) : undefined;
        if (linked) {
          setSelectedVacancyId(linked.vacancy_id);
          setOpenedFromPortal(true);
          setApplicantStep('extract-cv');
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

  // Current Selected Vacancy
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

  // Handler: When CV extraction succeeds
  const handleCvExtracted = (extractedForm: CandidateDigitalForm) => {
    setDraftForm(extractedForm);
    setApplicantStep('digital-form');
    showToast('CV berhasil diekstrak ke draf digital!');
  };

  // Handler: Skip to blank form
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

  // Handler: Submit Single Position Form
  const handleSubmitSingle = async (formData: CandidateDigitalForm) => {
    setIsSubmitting(true);
    try {
      const resultDossier = await submitCandidate(formData);
      setSubmissionReceipt(resultDossier);
      if (hrUser) await refreshDossiers();
      showToast('Formulir berhasil dikirim.');
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Gagal mengirim formulir';
      showToast(msg, 'error');
    } finally {
      setIsSubmitting(false);
    }
  };

  // Handler: Submit Multi Position Program Form
  const handleSubmitMulti = async (formData: CandidateDigitalForm, priorityIds: string[]) => {
    setIsSubmitting(true);
    try {
      const result = await submitMultiPosition(formData, priorityIds);
      setSubmissionReceipt(result);
      if (hrUser) await refreshDossiers();
      showToast('Formulir berhasil dikirim.');
    } catch (err: unknown) {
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

  const handleLogout = async () => {
    await logout();
    if (activePortal === 'admin') setActivePortal('hr');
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

  // HR: perbarui satu dossier di daftar setelah ubah status / nilai ulang
  const handleDossierUpdated = (updated: CandidateScoreDossier) => {
    setDossiers((prev) =>
      prev.map((d) => (d.application_id === updated.application_id ? updated : d))
    );
    setActiveDossierDetail(updated);
  };

  // Filtered Dossiers for Leaderboard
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
      // Visual Band Filter
      if (selectedBand !== 'Semua' && d.visual_band !== selectedBand) {
        return false;
      }
      // Min Score Threshold
      if (minScore > 0 && (d.final_score === null || d.final_score < minScore)) {
        return false;
      }
      // Search Query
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
      {/* Global Anti-Slop Navbar */}
      <Navbar
        activePortal={activePortal}
        onSelectPortal={(portal) => {
          setActivePortal(portal);
          if (portal === 'hr' && hrUser) refreshDossiers();
        }}
        dossierCount={dossiers.length}
        hrUser={hrUser}
        onLogout={handleLogout}
      />

      {/* Toast Notification Pill */}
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

      {/* Main Content Area */}
      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-6">
        {isLoadingVacancies ? (
          <div className="flex flex-col items-center justify-center p-16 space-y-3">
            <div className="w-8 h-8 border-2 border-[#1B4938]/20 border-t-[#1B4938] rounded-full animate-spin" />
            <p className="text-xs font-mono text-[#385145]">Memuat konfigurasi formasi lowongan...</p>
          </div>
        ) : activePortal === 'applicant' ? (
          /* ========================================================
             PORTAL PELAMAR (FORM-FIRST PARADIGM)
             ======================================================== */
          <div className="space-y-6">
            {/* Applicant Flow Stepper */}
            <div className="p-2.5 rounded-xl border border-[#D5DFD9] bg-[#FCFDFC] flex items-center justify-between overflow-x-auto text-xs font-mono shadow-tactile-sm">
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
                    <span>Portal Lowongan (simulasi)</span>
                  </button>

                  <ArrowRight className="w-4 h-4 text-[#768F83] flex-shrink-0 mx-2" />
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

              <ArrowRight className="w-4 h-4 text-[#768F83] flex-shrink-0 mx-2" />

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
            </div>

            {/* Step 1: Select Vacancy */}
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
                    className="inline-flex items-center gap-2 px-6 py-2.5 rounded-lg bg-[#1B4938] hover:bg-[#265B46] text-white text-xs font-bold transition-all shadow-tactile hover:shadow-glow-primary"
                  >
                    <span>Lanjut ke Unggah CV ({activeVacancy.position_title})</span>
                    <ArrowRight className="w-4 h-4" />
                  </button>
                </div>
              </div>
            )}

            {/* Step 2: Upload / Extract CV */}
            {applicantStep === 'extract-cv' && (
              <div className="space-y-6">
                <div className="p-3.5 rounded-xl border border-[#BBE5CD] bg-[#EBF6EF] flex items-center justify-between text-xs shadow-tactile-sm">
                  <div className="flex items-center gap-2">
                    <span className="text-[#385145]">Target Lowongan:</span>
                    <span className="font-bold text-[#124B2E]">
                      {activeVacancy.position_title} ({activeVacancy.vacancy_id})
                    </span>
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
                  onSkipToManual={handleSkipToBlankForm}
                />
              </div>
            )}

            {/* Step 3: Review and Edit Form-First Digital Application */}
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
        ) : activePortal === 'admin' && hrUser.role === 'admin' ? (
          <div className="space-y-5">
            <div role="tablist" aria-label="Menu admin" className="inline-flex p-1 rounded-xl bg-[#EBF1EE] border border-[#D5DFD9]">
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
                  {tab === 'lowongan' ? 'Lowongan' : 'Master Kampus'}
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
          /* ========================================================
             DASHBOARD HR EVALUASI & LEADERBOARD RANKING
             ======================================================== */
          <div className="space-y-6">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-[#D5DFD9] pb-3">
              <div>
                <h1 className="text-xl font-bold text-[#13221C] flex items-center gap-2.5">
                  <ShieldCheck className="w-6 h-6 text-[#1B4938]" />
                  <span>Leaderboard Hasil Evaluasi &amp; Screening HR</span>
                </h1>
                <p className="text-xs text-[#385145] mt-0.5">
                  Kandidat diurutkan berdasarkan skor penilaian. Tidak ada penolakan otomatis; status diubah HR secara manual.
                </p>
              </div>

              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => setActivePortal('applicant')}
                  className="px-3.5 py-1.5 rounded-lg bg-[#1B4938] hover:bg-[#265B46] text-white text-xs font-semibold shadow-tactile transition-colors"
                >
                  + Tambah Pelamar Baru
                </button>
              </div>
            </div>

            {/* Filter Bar & Telemetry */}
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

            {/* High Density Table */}
            <LeaderboardTable
              dossiers={filteredDossiers}
              onOpenDossier={(dos) => setActiveDossierDetail(dos)}
            />
          </div>
        )}
      </main>

      {/* Submission Receipt Modal */}
      {submissionReceipt && (
        <SubmissionReceiptModal
          dossier={submissionReceipt}
          onClose={() => setSubmissionReceipt(null)}
          onGoToHrDashboard={() => {
            setSubmissionReceipt(null);
            setActivePortal('hr');
          }}
        />
      )}

      {/* Deep Dossier Evaluation Modal */}
      {activeDossierDetail && (
        <DossierModal
          dossier={activeDossierDetail}
          onClose={() => setActiveDossierDetail(null)}
          onUpdated={handleDossierUpdated}
        />
      )}

      {/* Clean Tactile Footer */}
      <footer className="mt-auto border-t border-[#D5DFD9] py-4 bg-[#FCFDFC]">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex flex-col sm:flex-row items-center justify-between gap-2 text-xs text-[#385145] font-mono">
          <div className="flex items-center gap-2">
            <span>Candidate Screening &amp; Ranking Platform</span>
            <span>•</span>
            <span>RFC SPEC-CSR-2026-RECRUIT-01</span>
          </div>
          <div>
            Universal 4-Dimension Deterministic Scoring &amp; Anti-Bias Pipeline
          </div>
        </div>
      </footer>
    </div>
  );
}

export default App;
