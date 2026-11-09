import React, { useState } from 'react';
import {
  ShieldAlert,
  User,
  GraduationCap,
  Briefcase,
  FolderGit2,
  Cpu,
  Languages,
  DollarSign,
  Plus,
  Trash2,
  CheckCircle2,
  ArrowLeft,
  Sparkles,
  Layers,
} from 'lucide-react';
import type {
  CandidateDigitalForm,
  EducationHistory,
  WorkExperience,
  CandidateProjectPortfolio,
  LanguageCertification,
  JobPositionRequirement,
} from '../../types';
import { CustomSelect, type Option } from '../ui/CustomSelect';
import { CurrencyInput } from '../ui/CurrencyInput';
import { TagInput } from '../ui/TagInput';

interface ApplicantDigitalFormProps {
  initialData: CandidateDigitalForm;
  vacancy: JobPositionRequirement;
  allVacancies: JobPositionRequirement[];
  onSubmitSingle: (form: CandidateDigitalForm) => Promise<void>;
  onSubmitMulti: (
    form: CandidateDigitalForm,
    positionIds: string[],
    evaluateAllAi: boolean
  ) => Promise<void>;
  onBackToExtract: () => void;
  isSubmitting: boolean;
}

const EDUCATION_LEVEL_OPTIONS: Option[] = [
  { value: 'SMA/SMK', label: 'SMA / SMK' },
  { value: 'D3', label: 'Diploma 3 (D3)' },
  { value: 'D4/S1', label: 'Sarjana Terapan / S1 (D4/S1)', badge: 'Rekomendasi' },
  { value: 'S2', label: 'Magister / Master (S2)' },
  { value: 'S3', label: 'Doktor (S3)' },
];

const LANGUAGE_TYPE_OPTIONS: Option[] = [
  { value: 'TOEFL_ITP', label: 'TOEFL ITP (Skala 310 - 677)' },
  { value: 'TOEFL_IBT', label: 'TOEFL iBT (Skala 0 - 120)' },
  { value: 'IELTS', label: 'IELTS (Skala 0.0 - 9.0)' },
  { value: 'TOEIC', label: 'TOEIC (Skala 10 - 990)' },
  { value: 'OTHER', label: 'Sertifikasi Bahasa Lainnya' },
];

export const ApplicantDigitalForm: React.FC<ApplicantDigitalFormProps> = ({
  initialData,
  vacancy,
  allVacancies,
  onSubmitSingle,
  onSubmitMulti,
  onBackToExtract,
  isSubmitting,
}) => {
  const [form, setForm] = useState<CandidateDigitalForm>(initialData);
  const [errors, setErrors] = useState<Record<string, string>>({});

  // Multi-position program state
  const isProgram = Boolean(vacancy.is_program_vacancy);
  const otherProgramVacancies = allVacancies.filter(
    (v) => v.vacancy_id !== vacancy.vacancy_id && v.is_program_vacancy
  );
  const [secondChoiceVacancyId, setSecondChoiceVacancyId] = useState<string>(
    otherProgramVacancies[0]?.vacancy_id || 'VAC-MT-BIZ-05'
  );
  const [evaluateAllAi, setEvaluateAllAi] = useState<boolean>(false);

  // Field change helpers
  const updateField = <K extends keyof CandidateDigitalForm>(
    key: K,
    value: CandidateDigitalForm[K]
  ) => {
    setForm((prev) => ({ ...prev, [key]: value }));
    if (errors[key as string]) {
      setErrors((prev) => {
        const next = { ...prev };
        delete next[key as string];
        return next;
      });
    }
  };

  // Education Helpers
  const addEducation = () => {
    const newEdu: EducationHistory = {
      institution_name: '',
      degree_level: 'D4/S1',
      major: '',
      gpa: 3.5,
      graduation_year: new Date().getFullYear(),
    };
    updateField('educations', [...form.educations, newEdu]);
  };

  const updateEducation = (index: number, patch: Partial<EducationHistory>) => {
    const nextEdus = form.educations.map((edu, idx) =>
      idx === index ? { ...edu, ...patch } : edu
    );
    updateField('educations', nextEdus);
  };

  const removeEducation = (index: number) => {
    if (form.educations.length <= 1) return;
    updateField('educations', form.educations.filter((_, idx) => idx !== index));
  };

  // Experience Helpers
  const addExperience = () => {
    const newExp: WorkExperience = {
      company_name: '',
      job_title: '',
      duration_months: 12,
      job_scope_description: '',
    };
    updateField('experiences', [...form.experiences, newExp]);
  };

  const updateExperience = (index: number, patch: Partial<WorkExperience>) => {
    const nextExps = form.experiences.map((exp, idx) =>
      idx === index ? { ...exp, ...patch } : exp
    );
    updateField('experiences', nextExps);
  };

  const removeExperience = (index: number) => {
    updateField('experiences', form.experiences.filter((_, idx) => idx !== index));
  };

  // Portfolio Helpers
  const addPortfolio = () => {
    const newPort: CandidateProjectPortfolio = {
      project_name: '',
      role_description: '',
      technologies_used: [],
      project_url: '',
    };
    updateField('portfolios', [...form.portfolios, newPort]);
  };

  const updatePortfolio = (index: number, patch: Partial<CandidateProjectPortfolio>) => {
    const nextPorts = form.portfolios.map((port, idx) =>
      idx === index ? { ...port, ...patch } : port
    );
    updateField('portfolios', nextPorts);
  };

  const removePortfolio = (index: number) => {
    updateField('portfolios', form.portfolios.filter((_, idx) => idx !== index));
  };

  // Language Helpers
  const addLanguage = () => {
    const newLang: LanguageCertification = {
      test_type: 'TOEFL_ITP',
      score: 550,
      certificate_year: new Date().getFullYear(),
    };
    updateField('languages', [...form.languages, newLang]);
  };

  const updateLanguage = (index: number, patch: Partial<LanguageCertification>) => {
    const nextLangs = form.languages.map((l, idx) =>
      idx === index ? { ...l, ...patch } : l
    );
    updateField('languages', nextLangs);
  };

  const removeLanguage = (index: number) => {
    updateField('languages', form.languages.filter((_, idx) => idx !== index));
  };

  // Form Validation
  const validateForm = (): boolean => {
    const newErrors: Record<string, string> = {};

    if (!form.full_name?.trim()) newErrors.full_name = 'Nama lengkap wajib diisi.';
    if (!form.email_address?.trim()) newErrors.email_address = 'Email wajib diisi.';
    if (!form.phone_number?.trim()) newErrors.phone_number = 'Nomor telepon wajib diisi.';

    if (!form.educations || form.educations.length === 0) {
      newErrors.educations = 'Minimal 1 riwayat pendidikan wajib dicantumkan.';
    } else {
      form.educations.forEach((edu, idx) => {
        if (!edu.institution_name?.trim()) {
          newErrors[`edu_inst_${idx}`] = 'Nama perguruan tinggi / sekolah wajib diisi.';
        }
        if (edu.gpa < 0 || edu.gpa > 4.0 || isNaN(edu.gpa)) {
          newErrors[`edu_gpa_${idx}`] = 'IPK harus berada pada rentang 0.00 - 4.00';
        }
      });
    }

    if (!form.skills || form.skills.length === 0) {
      newErrors.skills = 'Minimal cantumkan 1 keahlian teknis / kompetensi.';
    }

    if (!form.preference?.current_domicile?.trim()) {
      newErrors.domicile = 'Domisili saat ini wajib diisi.';
    }

    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!validateForm()) {
      window.scrollTo({ top: 0, behavior: 'smooth' });
      return;
    }

    if (isProgram) {
      await onSubmitMulti(form, [vacancy.vacancy_id, secondChoiceVacancyId], evaluateAllAi);
    } else {
      await onSubmitSingle(form);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-6">
      {/* Header Bar */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-tig-border pb-4">
        <div>
          <button
            type="button"
            onClick={onBackToExtract}
            className="inline-flex items-center gap-1.5 text-xs text-slate-400 hover:text-white mb-1.5 transition-colors"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            <span>Kembali ke Ekstraksi Berkas</span>
          </button>
          <h2 className="text-xl font-bold text-white flex items-center gap-2">
            <span>Draf Formulir Digital Kandidat</span>
            <span className="text-xs font-mono px-2 py-0.5 rounded bg-sky-950 text-sky-400 border border-sky-800">
              {form.application_id}
            </span>
          </h2>
          <p className="text-xs text-slate-400 mt-0.5">
            Form-First Ground Truth: Tinjau dan perbaiki data hasil ekstraksi sebelum melakukan konfirmasi evaluasi.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <span className="text-xs font-mono text-slate-400">Melamar Formasi:</span>
          <span className="text-xs font-mono font-semibold px-2.5 py-1 rounded bg-slate-800 text-sky-300 border border-slate-700">
            {vacancy.position_title}
          </span>
        </div>
      </div>

      {/* Anti-Bias PII Isolation Gate Notice */}
      <div className="p-4 rounded-xl bg-sky-950/40 border border-sky-700/60 shadow-tactile flex items-start gap-3.5">
        <div className="w-9 h-9 rounded-lg bg-sky-900/60 border border-sky-600/50 flex items-center justify-center flex-shrink-0 text-sky-300">
          <ShieldAlert className="w-5 h-5 text-sky-400" />
        </div>
        <div className="space-y-1 text-xs">
          <h4 className="font-bold text-sky-200">
            Karantina Data Pribadi (Anti-Bias PII Quarantine Gate)
          </h4>
          <p className="text-slate-300 leading-relaxed">
            Sesuai standar resmi TIG (<span className="font-mono text-sky-400">SPEC-TIG-2026-RECRUIT-01</span>), data identitas diri (Nama, No HP, Email, Agama, Gender, Tanggal Lahir) akan secara otomatis dipisahkan dan dikarantina dalam brankas terisolasi. Model AI penilaian hanya akan menerima parameter kualifikasi murni untuk menjamin keputusan bebas bias.
          </p>
        </div>
      </div>

      {/* SECTION 1: DATA IDENTITAS & KONTAK (QUARANTINED) */}
      <div className="p-5 rounded-xl border border-slate-800 bg-tig-surfaceCard space-y-4">
        <div className="flex items-center justify-between border-b border-slate-800/80 pb-2.5">
          <h3 className="text-sm font-bold text-white flex items-center gap-2">
            <User className="w-4 h-4 text-sky-400" />
            <span>1. Data Identitas Diri &amp; Kontak (Akan Dikarantina)</span>
          </h3>
          <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-amber-500/10 text-amber-300 border border-amber-500/30">
            HR Eyes Only
          </span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-1.5">
              Nama Lengkap <span className="text-rose-400">*</span>
            </label>
            <input
              type="text"
              value={form.full_name}
              onChange={(e) => updateField('full_name', e.target.value)}
              placeholder="Contoh: Rizky Pratama"
              className="w-full px-3.5 py-2 rounded-lg bg-tig-surfaceElevated border border-slate-700 text-sm text-slate-100 placeholder-slate-500 focus:border-sky-500 focus:ring-1 focus:ring-sky-500 outline-none"
            />
            {errors.full_name && (
              <p className="mt-1 text-xs text-rose-400">{errors.full_name}</p>
            )}
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-1.5">
              Alamat Email Aktif <span className="text-rose-400">*</span>
            </label>
            <input
              type="email"
              value={form.email_address}
              onChange={(e) => updateField('email_address', e.target.value)}
              placeholder="Contoh: rizky@example.com"
              className="w-full px-3.5 py-2 rounded-lg bg-tig-surfaceElevated border border-slate-700 text-sm text-slate-100 placeholder-slate-500 focus:border-sky-500 focus:ring-1 focus:ring-sky-500 outline-none font-mono"
            />
            {errors.email_address && (
              <p className="mt-1 text-xs text-rose-400">{errors.email_address}</p>
            )}
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-1.5">
              Nomor WhatsApp / HP <span className="text-rose-400">*</span>
            </label>
            <input
              type="tel"
              value={form.phone_number}
              onChange={(e) => updateField('phone_number', e.target.value)}
              placeholder="Contoh: 081234567890"
              className="w-full px-3.5 py-2 rounded-lg bg-tig-surfaceElevated border border-slate-700 text-sm text-slate-100 placeholder-slate-500 focus:border-sky-500 focus:ring-1 focus:ring-sky-500 outline-none font-mono"
            />
            {errors.phone_number && (
              <p className="mt-1 text-xs text-rose-400">{errors.phone_number}</p>
            )}
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-1.5">
              Kota / Domisili Saat Ini <span className="text-rose-400">*</span>
            </label>
            <input
              type="text"
              value={form.preference.current_domicile}
              onChange={(e) =>
                updateField('preference', {
                  ...form.preference,
                  current_domicile: e.target.value,
                })
              }
              placeholder="Contoh: Jakarta Selatan"
              className="w-full px-3.5 py-2 rounded-lg bg-tig-surfaceElevated border border-slate-700 text-sm text-slate-100 placeholder-slate-500 focus:border-sky-500 focus:ring-1 focus:ring-sky-500 outline-none"
            />
            {errors.domicile && (
              <p className="mt-1 text-xs text-rose-400">{errors.domicile}</p>
            )}
          </div>
        </div>
      </div>

      {/* SECTION 2: RIWAYAT PENDIDIKAN */}
      <div className="p-5 rounded-xl border border-slate-800 bg-tig-surfaceCard space-y-4">
        <div className="flex items-center justify-between border-b border-slate-800/80 pb-2.5">
          <div>
            <h3 className="text-sm font-bold text-white flex items-center gap-2">
              <GraduationCap className="w-4 h-4 text-sky-400" />
              <span>2. Riwayat Pendidikan Formal</span>
            </h3>
            <p className="text-[11px] text-slate-400">
              Bobot Dimensi: 15%. Engine melakukan pencocokan klaster kampus (Tier 1/2/3) dan validasi ambang IPK.
            </p>
          </div>
          <button
            type="button"
            onClick={addEducation}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-semibold border border-slate-700 transition-colors"
          >
            <Plus className="w-3.5 h-3.5" />
            <span>Tambah Pendidikan</span>
          </button>
        </div>

        {form.educations.map((edu, idx) => (
          <div
            key={idx}
            className="p-4 rounded-lg border border-slate-800/90 bg-tig-surfaceElevated/50 space-y-3 relative group"
          >
            <div className="flex items-center justify-between">
              <span className="text-xs font-mono font-semibold text-sky-400">
                Pendidikan #{idx + 1}
              </span>
              {form.educations.length > 1 && (
                <button
                  type="button"
                  onClick={() => removeEducation(idx)}
                  className="text-slate-500 hover:text-rose-400 text-xs flex items-center gap-1 transition-colors"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                  <span>Hapus</span>
                </button>
              )}
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-3">
              <div className="lg:col-span-2">
                <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-1">
                  Nama Perguruan Tinggi / Sekolah <span className="text-rose-400">*</span>
                </label>
                <input
                  type="text"
                  value={edu.institution_name}
                  onChange={(e) =>
                    updateEducation(idx, { institution_name: e.target.value })
                  }
                  placeholder="Contoh: Universitas Indonesia / ITB"
                  className="w-full px-3 py-2 rounded-lg bg-tig-surfaceCard border border-slate-700 text-sm text-slate-100 placeholder-slate-500 focus:border-sky-500 outline-none"
                />
              </div>

              <div>
                <CustomSelect
                  label="Jenjang Pendidikan"
                  options={EDUCATION_LEVEL_OPTIONS}
                  value={edu.degree_level}
                  onChange={(val) => updateEducation(idx, { degree_level: val })}
                />
              </div>

              <div>
                <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-1">
                  Program Studi / Jurusan
                </label>
                <input
                  type="text"
                  value={edu.major}
                  onChange={(e) => updateEducation(idx, { major: e.target.value })}
                  placeholder="Contoh: Teknik Informatika"
                  className="w-full px-3 py-2 rounded-lg bg-tig-surfaceCard border border-slate-700 text-sm text-slate-100 placeholder-slate-500 focus:border-sky-500 outline-none"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-1">
                  IPK (Skala 4.00) <span className="text-rose-400">*</span>
                </label>
                <input
                  type="number"
                  step="0.01"
                  min="0.0"
                  max="4.0"
                  value={edu.gpa}
                  onChange={(e) =>
                    updateEducation(idx, { gpa: parseFloat(e.target.value) || 0 })
                  }
                  className="w-full px-3 py-2 rounded-lg bg-tig-surfaceCard border border-slate-700 text-sm text-slate-100 font-mono focus:border-sky-500 outline-none"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-1">
                  Tahun Kelulusan
                </label>
                <input
                  type="number"
                  min="1980"
                  max="2035"
                  value={edu.graduation_year}
                  onChange={(e) =>
                    updateEducation(idx, {
                      graduation_year: parseInt(e.target.value, 10) || 2024,
                    })
                  }
                  className="w-full px-3 py-2 rounded-lg bg-tig-surfaceCard border border-slate-700 text-sm text-slate-100 font-mono focus:border-sky-500 outline-none"
                />
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* SECTION 3: PENGALAMAN KERJA & PORTOFOLIO */}
      <div className="p-5 rounded-xl border border-slate-800 bg-tig-surfaceCard space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-slate-800/80 pb-2.5">
          <div>
            <h3 className="text-sm font-bold text-white flex items-center gap-2">
              <Briefcase className="w-4 h-4 text-sky-400" />
              <span>3. Pengalaman Kerja &amp; Portofolio Proyek</span>
            </h3>
            <p className="text-[11px] text-slate-400">
              Bobot Dimensi: 35%. Evaluasi relevansi lingkup pekerjaan dan akumulasi durasi bulan.
            </p>
          </div>

          <div className="flex items-center gap-3">
            <label className="flex items-center gap-2 text-xs text-slate-300 cursor-pointer">
              <input
                type="checkbox"
                checked={form.is_fresh_graduate}
                onChange={(e) => updateField('is_fresh_graduate', e.target.checked)}
                className="rounded border-slate-700 bg-slate-800 text-sky-600 focus:ring-sky-500"
              />
              <span>Tandai sebagai Fresh Graduate</span>
            </label>

            <button
              type="button"
              onClick={addExperience}
              className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-semibold border border-slate-700 transition-colors"
            >
              <Plus className="w-3.5 h-3.5" />
              <span>Tambah Pengalaman</span>
            </button>
          </div>
        </div>

        {/* Experience List */}
        {form.experiences.length === 0 ? (
          <div className="p-4 rounded-lg bg-tig-surface/50 border border-dashed border-slate-800 text-center text-xs text-slate-500">
            Belum ada pengalaman kerja terdaftar. Jika Anda Fresh Graduate, tambahkan portofolio proyek di bawah.
          </div>
        ) : (
          form.experiences.map((exp, idx) => (
            <div
              key={idx}
              className="p-4 rounded-lg border border-slate-800/90 bg-tig-surfaceElevated/50 space-y-3"
            >
              <div className="flex items-center justify-between">
                <span className="text-xs font-mono font-semibold text-amber-400">
                  Pengalaman Kerja #{idx + 1}
                </span>
                <button
                  type="button"
                  onClick={() => removeExperience(idx)}
                  className="text-slate-500 hover:text-rose-400 text-xs flex items-center gap-1 transition-colors"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                  <span>Hapus</span>
                </button>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                <div>
                  <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-1">
                    Nama Perusahaan / Organisasi
                  </label>
                  <input
                    type="text"
                    value={exp.company_name}
                    onChange={(e) =>
                      updateExperience(idx, { company_name: e.target.value })
                    }
                    placeholder="Contoh: PT Solusi Cloud"
                    className="w-full px-3 py-2 rounded-lg bg-tig-surfaceCard border border-slate-700 text-sm text-slate-100 placeholder-slate-500 focus:border-sky-500 outline-none"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-1">
                    Posisi / Jabatan
                  </label>
                  <input
                    type="text"
                    value={exp.job_title}
                    onChange={(e) =>
                      updateExperience(idx, { job_title: e.target.value })
                    }
                    placeholder="Contoh: Backend Engineer"
                    className="w-full px-3 py-2 rounded-lg bg-tig-surfaceCard border border-slate-700 text-sm text-slate-100 placeholder-slate-500 focus:border-sky-500 outline-none"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-1">
                    Durasi Pengalaman (Bulan)
                  </label>
                  <input
                    type="number"
                    min="0"
                    max="600"
                    value={exp.duration_months}
                    onChange={(e) =>
                      updateExperience(idx, {
                        duration_months: parseInt(e.target.value, 10) || 0,
                      })
                    }
                    className="w-full px-3 py-2 rounded-lg bg-tig-surfaceCard border border-slate-700 text-sm text-slate-100 font-mono focus:border-sky-500 outline-none"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-1">
                  Uraian Tanggung Jawab &amp; Pencapaian Kerja
                </label>
                <textarea
                  rows={3}
                  value={exp.job_scope_description}
                  onChange={(e) =>
                    updateExperience(idx, { job_scope_description: e.target.value })
                  }
                  placeholder="Deskripsikan teknologi yang digunakan, skala sistem, dan hasil kerja spesifik..."
                  className="w-full px-3 py-2 rounded-lg bg-tig-surfaceCard border border-slate-700 text-sm text-slate-100 placeholder-slate-500 focus:border-sky-500 outline-none"
                />
              </div>
            </div>
          ))
        )}

        {/* Portofolio Proyek (Important for Fresh Grads) */}
        <div className="pt-3 border-t border-slate-800">
          <div className="flex items-center justify-between mb-3">
            <span className="text-xs font-bold text-slate-200 flex items-center gap-1.5">
              <FolderGit2 className="w-3.5 h-3.5 text-emerald-400" />
              <span>Portofolio Proyek Terpilih (Direkomendasikan untuk Fresh Graduate):</span>
            </span>
            <button
              type="button"
              onClick={addPortfolio}
              className="inline-flex items-center gap-1 text-xs text-sky-400 hover:text-sky-300 transition-colors"
            >
              <Plus className="w-3.5 h-3.5" />
              <span>Tambah Proyek</span>
            </button>
          </div>

          {form.portfolios.map((port, idx) => (
            <div
              key={idx}
              className="p-3.5 rounded-lg border border-slate-800 bg-tig-surfaceElevated/30 space-y-2 mb-2"
            >
              <div className="flex items-center justify-between">
                <span className="text-xs font-mono text-emerald-400">Proyek #{idx + 1}</span>
                <button
                  type="button"
                  onClick={() => removePortfolio(idx)}
                  className="text-slate-500 hover:text-rose-400 text-xs"
                >
                  <Trash2 className="w-3 h-3" />
                </button>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
                <input
                  type="text"
                  placeholder="Nama Proyek (contoh: Real-Time Payment Gateway)"
                  value={port.project_name}
                  onChange={(e) => updatePortfolio(idx, { project_name: e.target.value })}
                  className="px-3 py-1.5 rounded-md bg-tig-surfaceCard border border-slate-700 text-xs text-slate-100 outline-none"
                />
                <input
                  type="url"
                  placeholder="URL Repositori / Demo (Opsional)"
                  value={port.project_url || ''}
                  onChange={(e) => updatePortfolio(idx, { project_url: e.target.value })}
                  className="px-3 py-1.5 rounded-md bg-tig-surfaceCard border border-slate-700 text-xs text-slate-100 font-mono outline-none"
                />
              </div>

              <textarea
                rows={2}
                placeholder="Peran & ringkasan hasil proyek..."
                value={port.role_description}
                onChange={(e) => updatePortfolio(idx, { role_description: e.target.value })}
                className="w-full px-3 py-1.5 rounded-md bg-tig-surfaceCard border border-slate-700 text-xs text-slate-100 outline-none"
              />
            </div>
          ))}
        </div>
      </div>

      {/* SECTION 4: KEAHLIAN & TECH STACK */}
      <div className="p-5 rounded-xl border border-slate-800 bg-tig-surfaceCard space-y-4">
        <div className="border-b border-slate-800/80 pb-2.5">
          <h3 className="text-sm font-bold text-white flex items-center gap-2">
            <Cpu className="w-4 h-4 text-sky-400" />
            <span>4. Keahlian &amp; Tech Stack Terverifikasi</span>
          </h3>
          <p className="text-[11px] text-slate-400">
            Bobot Dimensi: 40% (Tertinggi). Sistem mencocokkan penguasaan stack terhadap persyaratan kompetensi formasi.
          </p>
        </div>

        <TagInput
          label="Daftar Keahlian / Tech Stack Anda"
          tags={form.skills}
          onChange={(newTags) => updateField('skills', newTags)}
          suggestions={vacancy.key_competencies}
          required
        />
        {errors.skills && <p className="text-xs text-rose-400">{errors.skills}</p>}
      </div>

      {/* SECTION 5: SERTIFIKASI BAHASA ASING */}
      <div className="p-5 rounded-xl border border-slate-800 bg-tig-surfaceCard space-y-4">
        <div className="flex items-center justify-between border-b border-slate-800/80 pb-2.5">
          <div>
            <h3 className="text-sm font-bold text-white flex items-center gap-2">
              <Languages className="w-4 h-4 text-sky-400" />
              <span>5. Sertifikasi Kecakapan Bahasa Asing</span>
            </h3>
            <p className="text-[11px] text-slate-400">
              Terstandarisasi TOEFL ITP / iBT, IELTS, atau TOEIC sebagai nilai tambah kualifikasi.
            </p>
          </div>
          <button
            type="button"
            onClick={addLanguage}
            className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-semibold border border-slate-700 transition-colors"
          >
            <Plus className="w-3.5 h-3.5" />
            <span>Tambah Sertifikasi</span>
          </button>
        </div>

        {form.languages.length === 0 ? (
          <div className="p-4 rounded-lg bg-tig-surface/50 border border-dashed border-slate-800 text-center text-xs text-slate-500">
            Belum ada sertifikasi bahasa ditambahkan. Tekan tombol di atas jika Anda memiliki skor TOEFL/IELTS.
          </div>
        ) : (
          form.languages.map((lang, idx) => (
            <div
              key={idx}
              className="p-3.5 rounded-lg border border-slate-800/90 bg-tig-surfaceElevated/50 flex flex-col md:flex-row md:items-center justify-between gap-3"
            >
              <div className="flex-1">
                <CustomSelect
                  label="Jenis Uji Kecakapan"
                  options={LANGUAGE_TYPE_OPTIONS}
                  value={String(lang.test_type)}
                  onChange={(val) => updateLanguage(idx, { test_type: val })}
                />
              </div>

              <div className="w-full md:w-36">
                <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-1.5">
                  Skor Perolehan
                </label>
                <input
                  type="number"
                  step="0.5"
                  value={lang.score}
                  onChange={(e) =>
                    updateLanguage(idx, { score: parseFloat(e.target.value) || 0 })
                  }
                  className="w-full px-3 py-2 rounded-lg bg-tig-surfaceCard border border-slate-700 text-sm text-slate-100 font-mono focus:border-sky-500 outline-none"
                />
              </div>

              <div className="w-full md:w-36">
                <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-1.5">
                  Tahun Tes
                </label>
                <input
                  type="number"
                  value={lang.certificate_year || 2023}
                  onChange={(e) =>
                    updateLanguage(idx, {
                      certificate_year: parseInt(e.target.value, 10) || 2023,
                    })
                  }
                  className="w-full px-3 py-2 rounded-lg bg-tig-surfaceCard border border-slate-700 text-sm text-slate-100 font-mono focus:border-sky-500 outline-none"
                />
              </div>

              <div className="pt-5 flex items-center justify-end">
                <button
                  type="button"
                  onClick={() => removeLanguage(idx)}
                  className="text-slate-500 hover:text-rose-400 p-2 rounded hover:bg-slate-800"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            </div>
          ))
        )}
      </div>

      {/* SECTION 6: PREFERENSI KERJA & KOMPENSASI */}
      <div className="p-5 rounded-xl border border-slate-800 bg-tig-surfaceCard space-y-4">
        <div className="border-b border-slate-800/80 pb-2.5">
          <h3 className="text-sm font-bold text-white flex items-center gap-2">
            <DollarSign className="w-4 h-4 text-sky-400" />
            <span>6. Preferensi Kerja &amp; Ekspektasi Kompensasi</span>
          </h3>
          <p className="text-[11px] text-slate-400">
            Bobot Dimensi: 10%. Penilaian keselarasan anggaran gaji posisi dan fleksibilitas penempatan.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <CurrencyInput
              label="Ekspektasi Gaji Pokok Bulanan (IDR)"
              value={form.preference.expected_salary}
              onChange={(val) =>
                updateField('preference', { ...form.preference, expected_salary: val })
              }
              min={1000000}
              max={100000000}
              hint={`Rentang anggaran formasi ${vacancy.position_title}: Rp ${vacancy.salary_bracket_min.toLocaleString('id-ID')} - Rp ${vacancy.salary_bracket_max.toLocaleString('id-ID')}`}
              required
            />
          </div>

          <div className="flex flex-col justify-center space-y-2 pt-2 md:pt-0">
            <label className="text-xs font-semibold uppercase tracking-wider text-slate-300">
              Kesiapan Relokasi &amp; Fleksibilitas Penugasan
            </label>
            <div className="p-3.5 rounded-lg border border-slate-800 bg-tig-surfaceElevated flex items-center justify-between">
              <div>
                <span className="text-xs font-medium text-slate-200 block">
                  Bersedia Relokasi / Penempatan Kerja
                </span>
                <span className="text-[11px] text-slate-400">
                  Siap ditempatkan di lokasi operasional ({vacancy.work_location})
                </span>
              </div>
              <input
                type="checkbox"
                checked={form.preference.willing_to_relocate}
                onChange={(e) =>
                  updateField('preference', {
                    ...form.preference,
                    willing_to_relocate: e.target.checked,
                  })
                }
                className="w-5 h-5 rounded border-slate-700 bg-slate-800 text-sky-600 focus:ring-sky-500 cursor-pointer"
              />
            </div>
          </div>
        </div>
      </div>

      {/* SECTION 7: PROGRAM MULTI-POSISI (KHUSUS LOWONGAN PROGRAM) */}
      {isProgram && (
        <div className="p-5 rounded-xl border border-amber-600/40 bg-amber-950/20 space-y-4">
          <div className="border-b border-amber-800/40 pb-2.5">
            <h3 className="text-sm font-bold text-amber-300 flex items-center gap-2">
              <Layers className="w-4 h-4 text-amber-400" />
              <span>7. Pengaturan Multi-Posisi Program (Khusus Jalur Trainee)</span>
            </h3>
            <p className="text-[11px] text-amber-200/80">
              Sesuai aturan Bab 5 Spesifikasi Rekrutmen TIG: Pelamar program dapat memilih 2 opsi posisi. Opsi 1 dinilai oleh AI, opsi 2 secara default mendapatkan skor fallback 85%.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-1">
                Pilihan Prioritas 1 (Utama)
              </label>
              <div className="px-3 py-2 rounded-lg bg-tig-surfaceCard border border-amber-600/50 text-xs font-medium text-amber-200 flex items-center justify-between">
                <span>{vacancy.position_title} ({vacancy.vacancy_id})</span>
                <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-amber-500/20 text-amber-300">
                  Prioritas #1
                </span>
              </div>
            </div>

            <div>
              <CustomSelect
                label="Pilihan Prioritas 2 (Sekunder)"
                options={otherProgramVacancies.map((v) => ({
                  value: v.vacancy_id,
                  label: v.position_title,
                  badge: v.vacancy_id,
                  description: `${v.work_location} • ${v.work_model}`,
                }))}
                value={secondChoiceVacancyId}
                onChange={(val) => setSecondChoiceVacancyId(val)}
              />
            </div>
          </div>

          <div className="pt-2 flex items-center gap-3">
            <input
              type="checkbox"
              id="eval_all_ai"
              checked={evaluateAllAi}
              onChange={(e) => setEvaluateAllAi(e.target.checked)}
              className="w-4 h-4 rounded border-slate-700 bg-slate-800 text-amber-600 focus:ring-amber-500"
            />
            <label htmlFor="eval_all_ai" className="text-xs text-slate-300 cursor-pointer">
              <span className="font-semibold text-white">Evaluasi AI Penuh untuk Opsi 2</span>{' '}
              <span className="text-slate-400">
                (Biarkan tidak dicentang untuk menggunakan perhitungan fallback deterministik 85% dari skor opsi 1)
              </span>
            </label>
          </div>
        </div>
      )}

      {/* SUBMISSION ACTION BAR */}
      <div className="sticky bottom-4 z-30 p-4 rounded-xl border border-slate-700 bg-tig-surfaceElevated/95 backdrop-blur-md shadow-tactile-lg flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div className="flex items-center gap-2 text-xs text-slate-300">
          <CheckCircle2 className="w-4 h-4 text-emerald-400 flex-shrink-0" />
          <span>
            Data siap dikirim. Setelah konfirmasi, sistem akan menerbitkan nomor tanda terima dan status awal{' '}
            <strong className="text-white font-mono">SELEKSI</strong>.
          </span>
        </div>

        <div className="flex items-center gap-2.5 self-end sm:self-auto">
          <button
            type="button"
            onClick={onBackToExtract}
            disabled={isSubmitting}
            className="px-4 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-semibold transition-colors disabled:opacity-50"
          >
            Batal
          </button>

          <button
            type="submit"
            disabled={isSubmitting}
            className="inline-flex items-center gap-2 px-6 py-2.5 rounded-lg bg-sky-600 hover:bg-sky-500 disabled:bg-slate-800 text-white text-xs font-bold transition-all shadow-tactile hover:shadow-glow-primary disabled:text-slate-500 disabled:cursor-not-allowed"
          >
            {isSubmitting ? (
              <>
                <div className="w-3.5 h-3.5 border-2 border-white/20 border-t-white rounded-full animate-spin" />
                <span>Memproses &amp; Karantina PII...</span>
              </>
            ) : (
              <>
                <Sparkles className="w-4 h-4 text-sky-200" />
                <span>Konfirmasi &amp; Kirim Lamaran</span>
              </>
            )}
          </button>
        </div>
      </div>
    </form>
  );
};
