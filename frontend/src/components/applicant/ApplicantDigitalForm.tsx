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
import { CampusInput } from '../ui/CampusInput';

interface ApplicantDigitalFormProps {
  initialData: CandidateDigitalForm;
  vacancy: JobPositionRequirement;
  allVacancies: JobPositionRequirement[];
  onSubmitSingle: (form: CandidateDigitalForm) => Promise<void>;
  onSubmitMulti: (form: CandidateDigitalForm, priorityIds: string[]) => Promise<void>;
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
  // Rule Bagian 7: kandidat dinilai terhadap semua opsi posisi program dan
  // boleh (tidak wajib) memilih urutan prioritas.
  const programOptions = isProgram
    ? allVacancies.filter((v) =>
        vacancy.program_id ? v.program_id === vacancy.program_id : v.vacancy_id === vacancy.vacancy_id
      )
    : [];
  const [priority1, setPriority1] = useState<string>('');
  const [priority2, setPriority2] = useState<string>('');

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
      degree_level: '',
      major: '',
      gpa: null,
      graduation_year: null,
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
      duration_months: null,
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
        if (!edu.degree_level) {
          newErrors[`edu_level_${idx}`] = 'Jenjang pendidikan wajib dipilih.';
        }
        if (edu.gpa === null || isNaN(edu.gpa)) {
          newErrors[`edu_gpa_${idx}`] = 'IPK wajib diisi.';
        } else if (edu.gpa < 0 || edu.gpa > 4.0) {
          newErrors[`edu_gpa_${idx}`] = 'IPK harus berada pada rentang 0.00 - 4.00';
        }
        if (edu.graduation_year === null || isNaN(edu.graduation_year)) {
          newErrors[`edu_year_${idx}`] = 'Tahun kelulusan wajib diisi.';
        }
      });
    }

    if (!form.skills || form.skills.length === 0) {
      newErrors.skills = 'Minimal cantumkan 1 keahlian teknis / kompetensi.';
    }

    form.experiences.forEach((exp, idx) => {
      if (!exp.job_title?.trim() || exp.job_title.trim().length < 2) {
        newErrors[`exp_title_${idx}`] = `Jabatan pada pengalaman ke-${idx + 1} wajib diisi.`;
      }
      if (!exp.company_name?.trim()) {
        newErrors[`exp_company_${idx}`] = `Nama perusahaan pada pengalaman ke-${idx + 1} wajib diisi.`;
      }
      if (exp.duration_months === null || isNaN(exp.duration_months)) {
        newErrors[`exp_duration_${idx}`] = 'Durasi pengalaman wajib diisi.';
      }
    });

    if (!form.preference?.expected_salary || form.preference.expected_salary <= 0) {
      newErrors.expected_salary = 'Ekspektasi gaji wajib diisi.';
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
      await onSubmitMulti(form, [priority1, priority2].filter(Boolean));
    } else {
      await onSubmitSingle(form);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-6">
      {/* Header Bar */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-[#D5DFD9] pb-4">
        <div>
          <button
            type="button"
            onClick={onBackToExtract}
            className="inline-flex items-center gap-1.5 text-xs text-[#385145] hover:text-[#13221C] mb-1.5 transition-colors"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            <span>Kembali ke Ekstraksi Berkas</span>
          </button>
          <h2 className="text-xl font-bold text-[#13221C] flex items-center gap-2">
            <span>Draf Formulir Digital Kandidat</span>
            <span className="text-xs font-mono px-2 py-0.5 rounded bg-[#EBF6EF] text-[#1B4938] border border-[#BBE5CD]">
              {form.application_id || 'Draf'}
            </span>
          </h2>
          <p className="text-xs text-[#385145] mt-0.5">
            Form-First Ground Truth: Tinjau dan perbaiki data hasil ekstraksi sebelum melakukan konfirmasi evaluasi.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <span className="text-xs font-mono text-[#385145]">Melamar Formasi:</span>
          <span className="text-xs font-mono font-semibold px-2.5 py-1 rounded bg-[#EBF1EE] text-[#124B2E] border border-[#D5DFD9]">
            {vacancy.position_title}
          </span>
        </div>
      </div>

      {Object.keys(errors).length > 0 && (
        <div
          role="alert"
          className="p-4 rounded-xl bg-[#FDEEEE] border border-[#F2C4C4] text-xs text-[#8C1819] space-y-1"
        >
          <p className="font-bold">Lengkapi kolom berikut sebelum mengirim:</p>
          <ul className="list-disc pl-5 space-y-0.5">
            {Object.entries(errors).map(([key, msg]) => (
              <li key={key}>{msg}</li>
            ))}
          </ul>
        </div>
      )}

      {(form.autofilled_fields?.length ?? 0) > 0 && (
        <p className="text-xs text-[#385145]">
          Sebagian kolom diisi otomatis dari CV. Kolom yang kosong tidak ditemukan di CV dan perlu
          Anda isi sendiri.
        </p>
      )}

      {(form.autofill_notes?.length ?? 0) > 0 && (
        <div className="p-4 rounded-xl bg-[#FEF6E8] border border-[#F8D8A7] text-xs text-[#7A3E02] space-y-1">
          <p className="font-bold">Periksa hasil pembacaan CV:</p>
          <ul className="list-disc pl-5 space-y-0.5">
            {form.autofill_notes!.map((note, idx) => (
              <li key={idx}>{note}</li>
            ))}
          </ul>
        </div>
      )}

      {/* Anti-Bias PII Isolation Gate Notice */}
      <div className="p-4 rounded-xl bg-[#EBF6EF] border border-[#BBE5CD] shadow-tactile flex items-start gap-3.5">
        <div className="w-9 h-9 rounded-lg bg-[#EBF1EE] border border-[#BBE5CD] flex items-center justify-center flex-shrink-0 text-[#124B2E]">
          <ShieldAlert className="w-5 h-5 text-[#1B4938]" />
        </div>
        <div className="space-y-1 text-xs">
          <h4 className="font-bold text-[#124B2E]">
            Karantina Data Pribadi (Anti-Bias PII Quarantine Gate)
          </h4>
          <p className="text-[#2D4439] leading-relaxed">
            Sesuai standar etika rekrutmen (<span className="font-mono text-[#1B4938]">SPEC-CSR-2026-RECRUIT-01</span>), data identitas diri (Nama, No HP, Email, Agama, Gender, Tanggal Lahir) akan secara otomatis dipisahkan dan dikarantina dalam brankas terisolasi. Model AI penilaian hanya akan menerima parameter kualifikasi murni untuk menjamin keputusan bebas bias.
          </p>
        </div>
      </div>

      {/* SECTION 1: DATA IDENTITAS & KONTAK (QUARANTINED) */}
      <div className="p-5 rounded-xl border border-[#D5DFD9] bg-[#FCFDFC] space-y-4">
        <div className="flex items-center justify-between border-b border-[#E2E9E5] pb-2.5">
          <h3 className="text-sm font-bold text-[#13221C] flex items-center gap-2">
            <User className="w-4 h-4 text-[#1B4938]" />
            <span>1. Data Identitas Diri &amp; Kontak (Akan Dikarantina)</span>
          </h3>
          <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-[#FEF6E8] text-[#7A3E02] border border-[#F8D8A7]">
            HR Eyes Only
          </span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-[#2D4439] mb-1.5">
              Nama Lengkap <span className="text-[#8C1819]">*</span>
            </label>
            <input
              type="text"
              value={form.full_name}
              onChange={(e) => updateField('full_name', e.target.value)}
              placeholder="Contoh: Rizky Pratama"
              className="w-full px-3.5 py-2 rounded-lg bg-[#F5F8F6] border border-[#D5DFD9] text-sm text-[#13221C] placeholder-[#768F83] focus:border-[#1B4938] focus:ring-1 focus:ring-[#1B4938] outline-none"
            />
            {errors.full_name && (
              <p className="mt-1 text-xs text-[#8C1819]">{errors.full_name}</p>
            )}
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-[#2D4439] mb-1.5">
              Alamat Email Aktif <span className="text-[#8C1819]">*</span>
            </label>
            <input
              type="email"
              value={form.email_address}
              onChange={(e) => updateField('email_address', e.target.value)}
              placeholder="Contoh: rizky@example.com"
              className="w-full px-3.5 py-2 rounded-lg bg-[#F5F8F6] border border-[#D5DFD9] text-sm text-[#13221C] placeholder-[#768F83] focus:border-[#1B4938] focus:ring-1 focus:ring-[#1B4938] outline-none font-mono"
            />
            {errors.email_address && (
              <p className="mt-1 text-xs text-[#8C1819]">{errors.email_address}</p>
            )}
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-[#2D4439] mb-1.5">
              Nomor WhatsApp / HP <span className="text-[#8C1819]">*</span>
            </label>
            <input
              type="tel"
              value={form.phone_number}
              onChange={(e) => updateField('phone_number', e.target.value)}
              placeholder="Contoh: 081234567890"
              className="w-full px-3.5 py-2 rounded-lg bg-[#F5F8F6] border border-[#D5DFD9] text-sm text-[#13221C] placeholder-[#768F83] focus:border-[#1B4938] focus:ring-1 focus:ring-[#1B4938] outline-none font-mono"
            />
            {errors.phone_number && (
              <p className="mt-1 text-xs text-[#8C1819]">{errors.phone_number}</p>
            )}
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-[#2D4439] mb-1.5">
              Kota / Domisili Saat Ini <span className="text-[#8C1819]">*</span>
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
              className="w-full px-3.5 py-2 rounded-lg bg-[#F5F8F6] border border-[#D5DFD9] text-sm text-[#13221C] placeholder-[#768F83] focus:border-[#1B4938] focus:ring-1 focus:ring-[#1B4938] outline-none"
            />
            {errors.domicile && (
              <p className="mt-1 text-xs text-[#8C1819]">{errors.domicile}</p>
            )}
          </div>
        </div>
      </div>

      {/* SECTION 2: RIWAYAT PENDIDIKAN */}
      <div className="p-5 rounded-xl border border-[#D5DFD9] bg-[#FCFDFC] space-y-4">
        <div className="flex items-center justify-between border-b border-[#E2E9E5] pb-2.5">
          <div>
            <h3 className="text-sm font-bold text-[#13221C] flex items-center gap-2">
              <GraduationCap className="w-4 h-4 text-[#1B4938]" />
              <span>2. Riwayat Pendidikan Formal</span>
            </h3>
            <p className="text-[11px] text-[#385145]">
              Bobot Dimensi: 15%. Engine melakukan pencocokan klaster kampus (Tier 1/2/3) dan validasi ambang IPK.
            </p>
          </div>
          <button
            type="button"
            onClick={addEducation}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#EBF1EE] hover:bg-[#D5DFD9] text-[#2D4439] text-xs font-semibold border border-[#D5DFD9] transition-colors"
          >
            <Plus className="w-3.5 h-3.5" />
            <span>Tambah Pendidikan</span>
          </button>
        </div>

        {form.educations.map((edu, idx) => (
          <div
            key={idx}
            className="p-4 rounded-lg border border-[#D5DFD9] bg-[#F5F8F6] space-y-3 relative group"
          >
            <div className="flex items-center justify-between">
              <span className="text-xs font-mono font-semibold text-[#1B4938]">
                Pendidikan #{idx + 1}
              </span>
              {form.educations.length > 1 && (
                <button
                  type="button"
                  onClick={() => removeEducation(idx)}
                  className="text-[#768F83] hover:text-[#8C1819] text-xs flex items-center gap-1 transition-colors"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                  <span>Hapus</span>
                </button>
              )}
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-3">
              <div className="lg:col-span-2">
                <label
                  htmlFor={`edu-inst-${idx}`}
                  className="block text-xs font-semibold uppercase tracking-wider text-[#2D4439] mb-1"
                >
                  Nama Perguruan Tinggi / Sekolah <span className="text-[#8C1819]">*</span>
                </label>
                <CampusInput
                  id={`edu-inst-${idx}`}
                  value={edu.institution_name}
                  onChange={(val) => updateEducation(idx, { institution_name: val })}
                  placeholder="Contoh: Universitas Indonesia / ITB"
                  className="w-full px-3 py-2 rounded-lg bg-[#FCFDFC] border border-[#D5DFD9] text-sm text-[#13221C] placeholder-[#768F83] focus:border-[#1B4938] outline-none"
                />
                <p className="mt-1 text-[11px] text-[#385145]">
                  Pilih dari saran atau ketik sendiri bila kampus tidak ada di daftar.
                </p>
              </div>

              <div>
                <CustomSelect
                  label="Jenjang Pendidikan"
                  options={EDUCATION_LEVEL_OPTIONS}
                  placeholder="Pilih jenjang..."
                  value={edu.degree_level}
                  onChange={(val) => updateEducation(idx, { degree_level: val })}
                />
              </div>

              <div>
                <label className="block text-xs font-semibold uppercase tracking-wider text-[#2D4439] mb-1">
                  Program Studi / Jurusan
                </label>
                <input
                  type="text"
                  value={edu.major}
                  onChange={(e) => updateEducation(idx, { major: e.target.value })}
                  placeholder="Contoh: Teknik Informatika"
                  className="w-full px-3 py-2 rounded-lg bg-[#FCFDFC] border border-[#D5DFD9] text-sm text-[#13221C] placeholder-[#768F83] focus:border-[#1B4938] outline-none"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold uppercase tracking-wider text-[#2D4439] mb-1">
                  IPK (Skala 4.00) <span className="text-[#8C1819]">*</span>
                </label>
                <input
                  type="number"
                  step="0.01"
                  min="0.0"
                  max="4.0"
                  value={edu.gpa ?? ''}
                  onChange={(e) =>
                    updateEducation(idx, {
                      gpa: e.target.value === '' ? null : parseFloat(e.target.value),
                    })
                  }
                  className="w-full px-3 py-2 rounded-lg bg-[#FCFDFC] border border-[#D5DFD9] text-sm text-[#13221C] font-mono focus:border-[#1B4938] outline-none"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold uppercase tracking-wider text-[#2D4439] mb-1">
                  Tahun Kelulusan
                </label>
                <input
                  type="number"
                  min="1980"
                  max="2035"
                  value={edu.graduation_year ?? ''}
                  onChange={(e) =>
                    updateEducation(idx, {
                      graduation_year:
                        e.target.value === '' ? null : parseInt(e.target.value, 10),
                    })
                  }
                  className="w-full px-3 py-2 rounded-lg bg-[#FCFDFC] border border-[#D5DFD9] text-sm text-[#13221C] font-mono focus:border-[#1B4938] outline-none"
                />
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* SECTION 3: PENGALAMAN KERJA & PORTOFOLIO */}
      <div className="p-5 rounded-xl border border-[#D5DFD9] bg-[#FCFDFC] space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-[#E2E9E5] pb-2.5">
          <div>
            <h3 className="text-sm font-bold text-[#13221C] flex items-center gap-2">
              <Briefcase className="w-4 h-4 text-[#1B4938]" />
              <span>3. Pengalaman Kerja &amp; Portofolio Proyek</span>
            </h3>
            <p className="text-[11px] text-[#385145]">
              Bobot Dimensi: 35%. Evaluasi relevansi lingkup pekerjaan dan akumulasi durasi bulan.
            </p>
          </div>

          <div className="flex items-center gap-3">
            <label className="flex items-center gap-2 text-xs text-[#2D4439] cursor-pointer">
              <input
                type="checkbox"
                checked={form.is_fresh_graduate}
                onChange={(e) => updateField('is_fresh_graduate', e.target.checked)}
                className="rounded border-[#D5DFD9] bg-[#EBF1EE] text-[#1B4938] focus:ring-[#1B4938]"
              />
              <span>Tandai sebagai Fresh Graduate</span>
            </label>

            <button
              type="button"
              onClick={addExperience}
              className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-[#EBF1EE] hover:bg-[#D5DFD9] text-[#2D4439] text-xs font-semibold border border-[#D5DFD9] transition-colors"
            >
              <Plus className="w-3.5 h-3.5" />
              <span>Tambah Pengalaman</span>
            </button>
          </div>
        </div>

        {/* Experience List */}
        {form.experiences.length === 0 ? (
          <div className="p-4 rounded-lg bg-[#EBF1EE] border border-dashed border-[#D5DFD9] text-center text-xs text-[#768F83]">
            Belum ada pengalaman kerja terdaftar. Jika Anda Fresh Graduate, tambahkan portofolio proyek di bawah.
          </div>
        ) : (
          form.experiences.map((exp, idx) => (
            <div
              key={idx}
              className="p-4 rounded-lg border border-[#D5DFD9] bg-[#F5F8F6] space-y-3"
            >
              <div className="flex items-center justify-between">
                <span className="text-xs font-mono font-semibold text-[#8A4C05]">
                  Pengalaman Kerja #{idx + 1}
                </span>
                <button
                  type="button"
                  onClick={() => removeExperience(idx)}
                  className="text-[#768F83] hover:text-[#8C1819] text-xs flex items-center gap-1 transition-colors"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                  <span>Hapus</span>
                </button>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                <div>
                  <label className="block text-xs font-semibold uppercase tracking-wider text-[#2D4439] mb-1">
                    Nama Perusahaan / Organisasi
                  </label>
                  <input
                    type="text"
                    value={exp.company_name}
                    onChange={(e) =>
                      updateExperience(idx, { company_name: e.target.value })
                    }
                    placeholder="Contoh: PT Solusi Cloud"
                    className="w-full px-3 py-2 rounded-lg bg-[#FCFDFC] border border-[#D5DFD9] text-sm text-[#13221C] placeholder-[#768F83] focus:border-[#1B4938] outline-none"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold uppercase tracking-wider text-[#2D4439] mb-1">
                    Posisi / Jabatan
                  </label>
                  <input
                    type="text"
                    value={exp.job_title}
                    onChange={(e) =>
                      updateExperience(idx, { job_title: e.target.value })
                    }
                    placeholder="Contoh: Backend Engineer"
                    className="w-full px-3 py-2 rounded-lg bg-[#FCFDFC] border border-[#D5DFD9] text-sm text-[#13221C] placeholder-[#768F83] focus:border-[#1B4938] outline-none"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold uppercase tracking-wider text-[#2D4439] mb-1">
                    Durasi Pengalaman (Bulan)
                  </label>
                  <input
                    type="number"
                    min="0"
                    max="600"
                    value={exp.duration_months ?? ''}
                    onChange={(e) =>
                      updateExperience(idx, {
                        duration_months:
                          e.target.value === '' ? null : parseInt(e.target.value, 10),
                      })
                    }
                    className="w-full px-3 py-2 rounded-lg bg-[#FCFDFC] border border-[#D5DFD9] text-sm text-[#13221C] font-mono focus:border-[#1B4938] outline-none"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold uppercase tracking-wider text-[#2D4439] mb-1">
                  Uraian Tanggung Jawab &amp; Pencapaian Kerja
                </label>
                <textarea
                  rows={3}
                  value={exp.job_scope_description}
                  onChange={(e) =>
                    updateExperience(idx, { job_scope_description: e.target.value })
                  }
                  placeholder="Deskripsikan teknologi yang digunakan, skala sistem, dan hasil kerja spesifik..."
                  className="w-full px-3 py-2 rounded-lg bg-[#FCFDFC] border border-[#D5DFD9] text-sm text-[#13221C] placeholder-[#768F83] focus:border-[#1B4938] outline-none"
                />
              </div>
            </div>
          ))
        )}

        {/* Portofolio Proyek (Important for Fresh Grads) */}
        <div className="pt-3 border-t border-[#D5DFD9]">
          <div className="flex items-center justify-between mb-3">
            <span className="text-xs font-bold text-[#2D4439] flex items-center gap-1.5">
              <FolderGit2 className="w-3.5 h-3.5 text-[#1B6C47]" />
              <span>Portofolio Proyek Terpilih (Direkomendasikan untuk Fresh Graduate):</span>
            </span>
            <button
              type="button"
              onClick={addPortfolio}
              className="inline-flex items-center gap-1 text-xs text-[#1B4938] hover:text-[#124B2E] transition-colors"
            >
              <Plus className="w-3.5 h-3.5" />
              <span>Tambah Proyek</span>
            </button>
          </div>

          {form.portfolios.map((port, idx) => (
            <div
              key={idx}
              className="p-3.5 rounded-lg border border-[#D5DFD9] bg-[#F5F8F6] space-y-2 mb-2"
            >
              <div className="flex items-center justify-between">
                <span className="text-xs font-mono text-[#1B6C47]">Proyek #{idx + 1}</span>
                <button
                  type="button"
                  onClick={() => removePortfolio(idx)}
                  className="text-[#768F83] hover:text-[#8C1819] text-xs"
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
                  className="px-3 py-1.5 rounded-md bg-[#FCFDFC] border border-[#D5DFD9] text-xs text-[#13221C] outline-none"
                />
                <input
                  type="url"
                  placeholder="URL Repositori / Demo (Opsional)"
                  value={port.project_url || ''}
                  onChange={(e) => updatePortfolio(idx, { project_url: e.target.value })}
                  className="px-3 py-1.5 rounded-md bg-[#FCFDFC] border border-[#D5DFD9] text-xs text-[#13221C] font-mono outline-none"
                />
              </div>

              <textarea
                rows={2}
                placeholder="Peran & ringkasan hasil proyek..."
                value={port.role_description}
                onChange={(e) => updatePortfolio(idx, { role_description: e.target.value })}
                className="w-full px-3 py-1.5 rounded-md bg-[#FCFDFC] border border-[#D5DFD9] text-xs text-[#13221C] outline-none"
              />
            </div>
          ))}
        </div>
      </div>

      {/* SECTION 4: KEAHLIAN & TECH STACK */}
      <div className="p-5 rounded-xl border border-[#D5DFD9] bg-[#FCFDFC] space-y-4">
        <div className="border-b border-[#E2E9E5] pb-2.5">
          <h3 className="text-sm font-bold text-[#13221C] flex items-center gap-2">
            <Cpu className="w-4 h-4 text-[#1B4938]" />
            <span>4. Keahlian &amp; Tech Stack Terverifikasi</span>
          </h3>
          <p className="text-[11px] text-[#385145]">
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
        {errors.skills && <p className="text-xs text-[#8C1819]">{errors.skills}</p>}
      </div>

      {/* SECTION 5: SERTIFIKASI BAHASA ASING */}
      <div className="p-5 rounded-xl border border-[#D5DFD9] bg-[#FCFDFC] space-y-4">
        <div className="flex items-center justify-between border-b border-[#E2E9E5] pb-2.5">
          <div>
            <h3 className="text-sm font-bold text-[#13221C] flex items-center gap-2">
              <Languages className="w-4 h-4 text-[#1B4938]" />
              <span>5. Sertifikasi Kecakapan Bahasa Asing</span>
            </h3>
            <p className="text-[11px] text-[#385145]">
              Terstandarisasi TOEFL ITP / iBT, IELTS, atau TOEIC sebagai nilai tambah kualifikasi.
            </p>
          </div>
          <button
            type="button"
            onClick={addLanguage}
            className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-[#EBF1EE] hover:bg-[#D5DFD9] text-[#2D4439] text-xs font-semibold border border-[#D5DFD9] transition-colors"
          >
            <Plus className="w-3.5 h-3.5" />
            <span>Tambah Sertifikasi</span>
          </button>
        </div>

        {form.languages.length === 0 ? (
          <div className="p-4 rounded-lg bg-[#EBF1EE] border border-dashed border-[#D5DFD9] text-center text-xs text-[#768F83]">
            Belum ada sertifikasi bahasa ditambahkan. Tekan tombol di atas jika Anda memiliki skor TOEFL/IELTS.
          </div>
        ) : (
          form.languages.map((lang, idx) => (
            <div
              key={idx}
              className="p-3.5 rounded-lg border border-[#D5DFD9] bg-[#F5F8F6] flex flex-col md:flex-row md:items-center justify-between gap-3"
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
                <label className="block text-xs font-semibold uppercase tracking-wider text-[#2D4439] mb-1.5">
                  Skor Perolehan
                </label>
                <input
                  type="number"
                  step="0.5"
                  value={lang.score}
                  onChange={(e) =>
                    updateLanguage(idx, { score: parseFloat(e.target.value) || 0 })
                  }
                  className="w-full px-3 py-2 rounded-lg bg-[#FCFDFC] border border-[#D5DFD9] text-sm text-[#13221C] font-mono focus:border-[#1B4938] outline-none"
                />
              </div>

              <div className="w-full md:w-36">
                <label className="block text-xs font-semibold uppercase tracking-wider text-[#2D4439] mb-1.5">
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
                  className="w-full px-3 py-2 rounded-lg bg-[#FCFDFC] border border-[#D5DFD9] text-sm text-[#13221C] font-mono focus:border-[#1B4938] outline-none"
                />
              </div>

              <div className="pt-5 flex items-center justify-end">
                <button
                  type="button"
                  onClick={() => removeLanguage(idx)}
                  className="text-[#768F83] hover:text-[#8C1819] p-2 rounded hover:bg-[#EBF1EE]"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            </div>
          ))
        )}
      </div>

      {/* SECTION 6: PREFERENSI KERJA & KOMPENSASI */}
      <div className="p-5 rounded-xl border border-[#D5DFD9] bg-[#FCFDFC] space-y-4">
        <div className="border-b border-[#E2E9E5] pb-2.5">
          <h3 className="text-sm font-bold text-[#13221C] flex items-center gap-2">
            <DollarSign className="w-4 h-4 text-[#1B4938]" />
            <span>6. Preferensi Kerja &amp; Ekspektasi Kompensasi</span>
          </h3>
          <p className="text-[11px] text-[#385145]">
            Bobot Dimensi: 10%. Penilaian keselarasan anggaran gaji posisi dan fleksibilitas penempatan.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <CurrencyInput
              label="Ekspektasi Gaji Pokok Bulanan (IDR)"
              value={form.preference.expected_salary ?? 0}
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
            <label className="text-xs font-semibold uppercase tracking-wider text-[#2D4439]">
              Kesiapan Relokasi &amp; Fleksibilitas Penugasan
            </label>
            <div className="p-3.5 rounded-lg border border-[#D5DFD9] bg-[#F5F8F6] flex items-center justify-between">
              <div>
                <span className="text-xs font-medium text-[#2D4439] block">
                  Bersedia Relokasi / Penempatan Kerja
                </span>
                <span className="text-[11px] text-[#385145]">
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
                className="w-5 h-5 rounded border-[#D5DFD9] bg-[#EBF1EE] text-[#1B4938] focus:ring-[#1B4938] cursor-pointer"
              />
            </div>
          </div>
        </div>
      </div>

      {/* SECTION 7: PROGRAM MULTI-POSISI (KHUSUS LOWONGAN PROGRAM) */}
      {isProgram && (
        <div className="p-5 rounded-xl border border-[#F8D8A7] bg-[#FEF6E8] space-y-4">
          <div className="border-b border-[#F8D8A7] pb-2.5">
            <h3 className="text-sm font-bold text-[#7A3E02] flex items-center gap-2">
              <Layers className="w-4 h-4 text-[#8A4C05]" />
              <span>7. Urutan Prioritas Posisi Program (Opsional)</span>
            </h3>
            <p className="text-[11px] text-[#7A3E02]">
              Anda dinilai terhadap semua {programOptions.length} opsi posisi dalam program ini. Bila Anda
              memilih urutan prioritas, skor utama diambil dari pilihan pertama. Bila tidak, sistem menetapkan
              dua posisi dengan skor tertinggi sebagai prioritas 1 dan 2.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <CustomSelect
              label="Prioritas 1"
              placeholder="Tidak memilih (ditetapkan sistem)"
              options={[
                { value: '', label: 'Tidak memilih (ditetapkan sistem)' },
                ...programOptions.map((v) => ({ value: v.vacancy_id, label: v.position_title })),
              ]}
              value={priority1}
              onChange={(val) => {
                setPriority1(val);
                if (!val || val === priority2) setPriority2('');
              }}
            />
            <CustomSelect
              label="Prioritas 2"
              placeholder="Tidak memilih (ditetapkan sistem)"
              disabled={!priority1}
              options={[
                { value: '', label: 'Tidak memilih (ditetapkan sistem)' },
                ...programOptions
                  .filter((v) => v.vacancy_id !== priority1)
                  .map((v) => ({ value: v.vacancy_id, label: v.position_title })),
              ]}
              value={priority2}
              onChange={(val) => setPriority2(val)}
            />
          </div>
        </div>
      )}

      {/* SUBMISSION ACTION BAR */}
      <div className="sticky bottom-4 z-30 p-4 rounded-xl border border-[#D5DFD9] bg-[#FCFDFC]/95 backdrop-blur-md shadow-tactile-lg flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div className="flex items-center gap-2 text-xs text-[#2D4439]">
          <CheckCircle2 className="w-4 h-4 text-[#1B6C47] flex-shrink-0" />
          <span>
            Data siap dikirim. Setelah konfirmasi, sistem akan menerbitkan nomor tanda terima dan status awal{' '}
            <strong className="text-[#13221C] font-mono">SELEKSI</strong>.
          </span>
        </div>

        <div className="flex items-center gap-2.5 self-end sm:self-auto">
          <button
            type="button"
            onClick={onBackToExtract}
            disabled={isSubmitting}
            className="px-4 py-2 rounded-lg bg-[#EBF1EE] hover:bg-[#D5DFD9] text-[#2D4439] text-xs font-semibold transition-colors disabled:opacity-50"
          >
            Batal
          </button>

          <button
            type="submit"
            disabled={isSubmitting}
            className="inline-flex items-center gap-2 px-6 py-2.5 rounded-lg bg-[#1B4938] hover:bg-[#265B46] disabled:bg-[#EBF1EE] text-white text-xs font-bold transition-all shadow-tactile hover:shadow-glow-primary disabled:text-[#768F83] disabled:cursor-not-allowed"
          >
            {isSubmitting ? (
              <>
                <div className="w-3.5 h-3.5 border-2 border-white/20 border-t-white rounded-full animate-spin" />
                <span>Memproses &amp; Karantina PII...</span>
              </>
            ) : (
              <>
                <Sparkles className="w-4 h-4 text-[#124B2E]" />
                <span>Konfirmasi &amp; Kirim Lamaran</span>
              </>
            )}
          </button>
        </div>
      </div>
    </form>
  );
};
