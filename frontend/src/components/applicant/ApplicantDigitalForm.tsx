import React, { useEffect, useState } from 'react';
import { ScoreRing } from '../ui/motion';
import { prefersReducedMotion } from '../../utils/motion';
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
  Check,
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

/** Sama dengan batas di server (QuarantinedPersonalInfo.social_media_links). */
const MAX_LINKS = 5;
const LINK_PATTERN = /^(https?:\/\/)?[^\s/]+\.[^\s/]+(\/\S*)?$/i;

interface ApplicantDigitalFormProps {
  initialData: CandidateDigitalForm;
  onDraftChange?: (form: CandidateDigitalForm) => void;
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

/** SMA/SMK tidak punya IPK, jadi kolom IPK-nya opsional. */
const gpaOptional = (degreeLevel: string) => degreeLevel === 'SMA/SMK';

export const ApplicantDigitalForm: React.FC<ApplicantDigitalFormProps> = ({
  initialData,
  onDraftChange,
  vacancy,
  allVacancies,
  onSubmitSingle,
  onSubmitMulti,
  onBackToExtract,
  isSubmitting,
}) => {
  const [form, setForm] = useState<CandidateDigitalForm>(initialData);
  const [errors, setErrors] = useState<Record<string, string>>({});

  useEffect(() => {
    onDraftChange?.(form);
  }, [form, onDraftChange]);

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

  const links = form.social_media_links ?? [];
  const addLink = () => updateField('social_media_links', [...links, '']);
  const updateLink = (index: number, value: string) =>
    updateField('social_media_links', links.map((l, idx) => (idx === index ? value : l)));
  const removeLink = (index: number) =>
    updateField('social_media_links', links.filter((_, idx) => idx !== index));

  const removeLanguage = (index: number) => {
    updateField('languages', form.languages.filter((_, idx) => idx !== index));
  };

  const validateForm = (): boolean => {
    const newErrors: Record<string, string> = {};

    if (!form.full_name?.trim()) newErrors.full_name = 'Nama lengkap wajib diisi.';
    if (!form.email_address?.trim()) newErrors.email_address = 'Email wajib diisi.';
    if (!form.phone_number?.trim()) newErrors.phone_number = 'Nomor telepon wajib diisi.';
    links.forEach((link, idx) => {
      const value = link.trim();
      if (value && !LINK_PATTERN.test(value)) {
        newErrors[`link_${idx}`] = 'Tautan belum benar. Contoh: https://github.com/nama-kamu';
      }
    });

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
          if (!gpaOptional(edu.degree_level)) newErrors[`edu_gpa_${idx}`] = 'IPK wajib diisi.';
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

    form.languages.forEach((lang, idx) => {
      const noScore = lang.score === null || lang.score === undefined || Number.isNaN(lang.score);
      if (lang.test_type === 'OTHER') {
        if (!lang.test_name?.trim()) newErrors[`lang_name_${idx}`] = 'Nama sertifikasi wajib diisi.';
        if (noScore && !lang.level?.trim()) newErrors[`lang_score_${idx}`] = 'Isi skor atau level.';
      } else if (noScore) {
        newErrors[`lang_score_${idx}`] = 'Skor wajib diisi.';
      }
    });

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

  // Tampilan
  const autofilled = new Set(form.autofilled_fields ?? []);
  const usedCv = autofilled.size > 0;
  const fromCv = (path: string) => autofilled.has(path);
  /** Kelas kolom: kilau bila terisi dari CV, kuning bila wajib tapi tidak ditemukan di CV. */
  const fieldCls = (path: string, empty: boolean, extra = '') =>
    `field${fromCv(path) && !empty ? ' from-cv' : ''}${usedCv && empty ? ' missing' : ''}${extra ? ` ${extra}` : ''}`;

  type SectionId = 'diri' | 'pendidikan' | 'pengalaman' | 'keahlian' | 'bahasa' | 'gaji' | 'program';
  const required: { section: SectionId; ok: boolean }[] = [
    { section: 'diri', ok: !!form.full_name?.trim() },
    { section: 'diri', ok: !!form.email_address?.trim() },
    { section: 'diri', ok: !!form.phone_number?.trim() },
    { section: 'diri', ok: !!form.preference.current_domicile?.trim() },
    ...form.educations.flatMap((edu) => [
      { section: 'pendidikan' as const, ok: !!edu.institution_name?.trim() },
      { section: 'pendidikan' as const, ok: !!edu.degree_level },
      { section: 'pendidikan' as const, ok: gpaOptional(edu.degree_level) || (edu.gpa !== null && !isNaN(edu.gpa)) },
      { section: 'pendidikan' as const, ok: edu.graduation_year !== null && !isNaN(edu.graduation_year) },
    ]),
    ...form.experiences.flatMap((exp) => [
      { section: 'pengalaman' as const, ok: !!exp.job_title?.trim() },
      { section: 'pengalaman' as const, ok: !!exp.company_name?.trim() },
      { section: 'pengalaman' as const, ok: exp.duration_months !== null && !isNaN(exp.duration_months) },
    ]),
    { section: 'keahlian', ok: form.skills.length > 0 },
    { section: 'gaji', ok: (form.preference.expected_salary ?? 0) > 0 },
  ];
  const missingDurations = form.experiences.filter((exp) => exp.duration_months === null || isNaN(exp.duration_months)).length;
  const doneCount = required.filter((r) => r.ok).length;
  const percent = Math.round((doneCount / required.length) * 100);
  const emptyIn = (id: SectionId) => required.filter((r) => r.section === id && !r.ok).length;

  const sections: { id: SectionId; label: string }[] = [
    { id: 'diri', label: 'Data Diri & Kontak' },
    { id: 'pendidikan', label: 'Riwayat Pendidikan' },
    { id: 'pengalaman', label: 'Pengalaman Kerja & Proyek' },
    { id: 'keahlian', label: 'Keahlian' },
    { id: 'bahasa', label: 'Sertifikat Bahasa' },
    { id: 'gaji', label: 'Gaji & Penempatan' },
    ...(isProgram ? [{ id: 'program' as const, label: 'Urutan Prioritas' }] : []),
  ];

  const jumpTo = (id: SectionId) => (e: React.MouseEvent) => {
    e.preventDefault();
    const el = document.getElementById(`form-${id}`);
    el?.scrollIntoView({ behavior: prefersReducedMotion() ? 'auto' : 'smooth', block: 'start' });
    el?.querySelector<HTMLElement>('h3')?.focus({ preventScroll: true });
  };

  const cvTag = (path: string) =>
    fromCv(path) ? (
      <span className="whitespace-nowrap px-2 py-px rounded-full bg-blue-100 text-blue-700 text-xs font-bold">Dari CV</span>
    ) : null;
  const missingHint = (empty: boolean) =>
    usedCv && empty ? <p className="m-0 mt-1.5 text-[13px] text-amber-800">Tidak ditemukan di CV, isi manual</p> : null;
  const fieldErr = (msg?: string) => (msg ? <p className="m-0 mt-1.5 text-sm text-red-700">{msg}</p> : null);
  const label = (htmlFor: string, text: React.ReactNode, path?: string, required = false) => (
    <label htmlFor={htmlFor} className="field-label flex flex-wrap items-center gap-x-2 gap-y-1">
      <span>
        {text}
        {required && (
          <>
            {' '}
            <span className="text-red-700" aria-hidden="true">*</span>
          </>
        )}
      </span>
      {path && cvTag(path)}
    </label>
  );

  const sectionCls = (delay: string) => `rv ${delay} lift-soft card p-5 sm:p-7 flex flex-col gap-5 scroll-mt-6`;
  const sectionHead = (Icon: React.ElementType, title: string, hint?: React.ReactNode, side?: React.ReactNode) => (
    <div className="flex flex-wrap justify-between gap-3 items-start">
      <div className="flex gap-3 items-start min-w-0">
        <span aria-hidden="true" className="w-10 h-10 rounded-xl bg-blue-50 text-accent flex items-center justify-center flex-shrink-0">
          <Icon className="w-5 h-5" />
        </span>
        <div className="min-w-0">
          <h3 tabIndex={-1} className="m-0 font-display text-[21px] font-bold text-slate-900 outline-none">
            {title}
          </h3>
          {hint && <p className="m-0 mt-0.5 text-sm text-slate-600">{hint}</p>}
        </div>
      </div>
      {side}
    </div>
  );
  const addBtn = 'btn btn-secondary btn-sm';
  const removeBtn =
    'inline-flex items-center justify-center gap-1.5 min-h-[40px] min-w-[40px] px-3 rounded-lg text-sm font-medium text-slate-600 hover:text-red-700 hover:bg-red-50 transition-colors';
  const entryCls = 'p-4 sm:p-5 rounded-2xl border border-slate-200 bg-slate-50/70 flex flex-col gap-4';
  const salaryEmpty = !(form.preference.expected_salary ?? 0);

  return (
    <form onSubmit={handleSubmit} className="flex flex-col gap-6">
      <div className="flex flex-wrap gap-7 items-start">
        <aside className="rv d2 w-full lg:w-[280px] lg:flex-shrink-0 lg:sticky lg:top-6 flex flex-col gap-4">
          <div className="card card-raised p-5 lg:p-6 flex lg:flex-col items-center gap-4 lg:gap-3 lg:text-center">
            <ScoreRing
              value={percent}
              size={96}
              stroke={10}
              color={percent === 100 ? '#10B981' : '#2563EB'}
              label={`Formulir ${percent} persen lengkap`}
            >
              <span className="font-display font-extrabold text-2xl text-slate-900 tabular-nums">{percent}%</span>
            </ScoreRing>
            <div className="flex flex-col gap-1">
              <span className="text-[15px] font-semibold text-slate-900">
                {percent === 100 ? 'Kolom wajib sudah lengkap' : 'Kolom wajib belum lengkap'}
              </span>
              <span className="text-sm text-slate-600">
                {percent === 100 ? 'Periksa lagi, lalu kirim lamaran.' : `${required.length - doneCount} kolom wajib belum diisi`}
              </span>
            </div>
          </div>
          <nav aria-label="Bagian formulir" className="hidden lg:flex card p-2 flex-col">
            {sections.map(({ id, label: text }) => {
              const empty = emptyIn(id);
              return (
                <a
                  key={id}
                  href={`#form-${id}`}
                  onClick={jumpTo(id)}
                  className="flex items-center justify-between gap-2 min-h-[44px] px-3.5 rounded-xl text-[15px] text-slate-700 hover:bg-slate-50 hover:text-slate-900 no-underline"
                >
                  <span className="min-w-0">{text}</span>
                  {empty > 0 ? (
                    <span className="flex-shrink-0 whitespace-nowrap text-xs font-bold text-amber-800 bg-amber-100 px-2.5 py-1 rounded-full">{empty} kosong</span>
                  ) : (
                    <Check role="img" aria-label="lengkap" className="w-4 h-4 flex-shrink-0 text-emerald-600" strokeWidth={2.6} />
                  )}
                </a>
              );
            })}
          </nav>
        </aside>

        <div className="flex-[999_1_560px] min-w-0 flex flex-col gap-5">
          {Object.keys(errors).length > 0 && (
            <div role="alert" className="rv p-5 rounded-2xl bg-red-50 border border-red-200 text-[15px] text-red-800 flex flex-col gap-1.5">
              <p className="m-0 font-bold">Lengkapi kolom berikut sebelum mengirim:</p>
              <ul className="m-0 list-disc pl-5 flex flex-col gap-0.5">
                {Object.entries(errors).map(([key, msg]) => (
                  <li key={key}>{msg}</li>
                ))}
              </ul>
            </div>
          )}

          {usedCv && (
            <div role="status" className="rv d3 card card-raised !rounded-2xl p-[18px] sm:px-5 flex gap-3.5 items-center">
              <span aria-hidden="true" className="w-10 h-10 rounded-xl bg-blue-50 text-accent flex items-center justify-center flex-shrink-0">
                <CheckCircle2 className="w-5 h-5" />
              </span>
              <p className="m-0 text-[15px] leading-normal text-slate-700">
                Sebagian kolom diisi otomatis dari CV. Kolom yang kosong tidak ditemukan di CV dan perlu kamu isi sendiri.
              </p>
            </div>
          )}

          {(form.autofill_notes?.length ?? 0) > 0 && (
            <div className="rv d3 p-5 rounded-2xl bg-amber-50 border border-amber-200 text-[15px] text-amber-900 flex flex-col gap-1.5">
              <p className="m-0 font-bold">Periksa hasil pembacaan CV:</p>
              <ul className="m-0 list-disc pl-5 flex flex-col gap-0.5">
                {form.autofill_notes!.map((note, idx) => (
                  <li key={idx}>{note}</li>
                ))}
              </ul>
            </div>
          )}

          <div className="rv d3 p-5 rounded-2xl bg-white border border-slate-200 flex items-start gap-3.5">
            <span aria-hidden="true" className="w-10 h-10 rounded-xl bg-emerald-50 text-emerald-700 flex items-center justify-center flex-shrink-0">
              <ShieldAlert className="w-5 h-5" />
            </span>
            <div className="flex flex-col gap-1 text-[15px]">
              <h4 className="m-0 font-bold text-slate-900">Data pribadi tidak ikut dinilai</h4>
              <p className="m-0 text-slate-600 leading-relaxed">
                Nama, nomor HP, dan email disimpan terpisah dan hanya bisa dibuka Recruiter. Penilaian AI hanya memakai
                pendidikan, pengalaman, keahlian, kemampuan bahasa, dan preferensi kerja. Usia, jenis kelamin,
                agama, dan media sosial tidak dipakai.
              </p>
            </div>
          </div>

          {/* 1. Data diri */}
          <section id="form-diri" className={sectionCls('d4')}>
            {sectionHead(
              User,
              '1. Data Diri & Kontak',
              undefined,
              <span className="text-[13px] font-medium text-amber-800 bg-amber-50 px-2.5 py-1 rounded-full">Hanya dilihat Recruiter</span>
            )}
            <div className="grid gap-4 sm:gap-5 grid-cols-1 md:grid-cols-2">
              <div>
                {label('f-name', 'Nama Lengkap', 'full_name', true)}
                <input
                  id="f-name"
                  type="text"
                  value={form.full_name}
                  onChange={(e) => updateField('full_name', e.target.value)}
                  placeholder="Nama lengkap sesuai KTP"
                  autoComplete="name"
                  aria-invalid={!!errors.full_name || undefined}
                  className={fieldCls('full_name', !form.full_name?.trim())}
                />
                {missingHint(!form.full_name?.trim())}
                {fieldErr(errors.full_name)}
              </div>
              <div>
                {label('f-email', 'Alamat Email Aktif', 'email_address', true)}
                <input
                  id="f-email"
                  type="email"
                  value={form.email_address}
                  onChange={(e) => updateField('email_address', e.target.value)}
                  placeholder="nama@email.com"
                  autoComplete="email"
                  aria-invalid={!!errors.email_address || undefined}
                  className={fieldCls('email_address', !form.email_address?.trim())}
                />
                {missingHint(!form.email_address?.trim())}
                {fieldErr(errors.email_address)}
              </div>
              <div>
                {label('f-phone', 'Nomor WhatsApp / HP', 'phone_number', true)}
                <input
                  id="f-phone"
                  type="tel"
                  value={form.phone_number}
                  onChange={(e) => updateField('phone_number', e.target.value)}
                  placeholder="08xxxxxxxxxx"
                  autoComplete="tel"
                  aria-invalid={!!errors.phone_number || undefined}
                  className={fieldCls('phone_number', !form.phone_number?.trim())}
                />
                {missingHint(!form.phone_number?.trim())}
                {fieldErr(errors.phone_number)}
              </div>
              <div>
                {label('f-domicile', 'Kota / Domisili Saat Ini', 'preference.current_domicile', true)}
                <input
                  id="f-domicile"
                  type="text"
                  value={form.preference.current_domicile}
                  onChange={(e) => updateField('preference', { ...form.preference, current_domicile: e.target.value })}
                  placeholder="Kota tempat tinggal sekarang"
                  aria-invalid={!!errors.domicile || undefined}
                  className={fieldCls('preference.current_domicile', !form.preference.current_domicile?.trim())}
                />
                {missingHint(!form.preference.current_domicile?.trim())}
                {fieldErr(errors.domicile)}
              </div>
            </div>

            <fieldset className="m-0 p-0 border-0 flex flex-col gap-3">
              <legend className="field-label flex flex-wrap items-center gap-x-2 gap-y-1 mb-1">
                <span>Tautan Profil & Portofolio</span>
                <span className="text-[13px] font-normal text-slate-600">(tidak wajib)</span>
                {cvTag('social_media_links')}
              </legend>
              <p className="m-0 -mt-1 text-[13px] text-slate-600">
                Misalnya LinkedIn, GitHub, atau situs portofolio. Hanya dilihat Recruiter dan tidak memengaruhi penilaian.
              </p>
              {links.map((link, idx) => (
                <div key={idx} className="flex items-start gap-2">
                  <div className="flex-1 min-w-0">
                    <input
                      id={`f-link-${idx}`}
                      type="url"
                      inputMode="url"
                      value={link}
                      onChange={(e) => updateLink(idx, e.target.value)}
                      placeholder="https://linkedin.com/in/nama-kamu"
                      aria-label={`Tautan ${idx + 1}`}
                      aria-invalid={!!errors[`link_${idx}`] || undefined}
                      className={fieldCls('social_media_links', !link.trim())}
                    />
                    {fieldErr(errors[`link_${idx}`])}
                  </div>
                  <button type="button" onClick={() => removeLink(idx)} className={removeBtn} aria-label={`Hapus tautan ${idx + 1}`}>
                    <Trash2 aria-hidden="true" className="w-4 h-4" />
                  </button>
                </div>
              ))}
              {links.length < MAX_LINKS && (
                <button type="button" onClick={addLink} className={`${addBtn} self-start`}>
                  <Plus aria-hidden="true" className="w-4 h-4" />
                  <span>Tambah tautan</span>
                </button>
              )}
            </fieldset>
          </section>

          {/* 2. Pendidikan */}
          <section id="form-pendidikan" className={sectionCls('d5')}>
            {sectionHead(
              GraduationCap,
              '2. Riwayat Pendidikan',
              'Isi mulai dari pendidikan terakhir.',
              <button type="button" onClick={addEducation} className={addBtn}>
                <Plus aria-hidden="true" className="w-4 h-4" />
                <span>Tambah Pendidikan</span>
              </button>
            )}
            {form.educations.map((edu, idx) => (
              <div key={idx} className={entryCls}>
                <div className="flex items-center justify-between gap-2">
                  <span className="text-sm font-semibold text-accent">Pendidikan #{idx + 1}</span>
                  {form.educations.length > 1 && (
                    <button type="button" onClick={() => removeEducation(idx)} className={removeBtn}>
                      <Trash2 aria-hidden="true" className="w-4 h-4" />
                      <span>Hapus</span>
                    </button>
                  )}
                </div>
                <div className="grid gap-4 grid-cols-1 sm:grid-cols-2">
                  <div className="sm:col-span-2">
                    {label(`edu-inst-${idx}`, 'Nama Perguruan Tinggi / Sekolah', `educations.${idx}.institution_name`, true)}
                    <CampusInput
                      id={`edu-inst-${idx}`}
                      value={edu.institution_name}
                      onChange={(val) => updateEducation(idx, { institution_name: val })}
                      placeholder="Nama kampus atau sekolah"
                      className={fieldCls(`educations.${idx}.institution_name`, !edu.institution_name?.trim())}
                    />
                    {missingHint(!edu.institution_name?.trim())}
                    <p className="m-0 mt-1.5 text-[13px] text-slate-600">
                      Pilih dari saran atau ketik sendiri bila kampus tidak ada di daftar.
                    </p>
                    {fieldErr(errors[`edu_inst_${idx}`])}
                  </div>
                  <div>
                    <CustomSelect
                      label="Jenjang Pendidikan"
                      options={EDUCATION_LEVEL_OPTIONS}
                      placeholder="Pilih jenjang..."
                      value={edu.degree_level}
                      onChange={(val) => updateEducation(idx, { degree_level: val })}
                    />
                    {fieldErr(errors[`edu_level_${idx}`])}
                  </div>
                  <div>
                    {label(`edu-major-${idx}`, 'Program Studi / Jurusan', `educations.${idx}.major`)}
                    <input
                      id={`edu-major-${idx}`}
                      type="text"
                      value={edu.major}
                      onChange={(e) => updateEducation(idx, { major: e.target.value })}
                      placeholder="Nama jurusan"
                      className={fieldCls(`educations.${idx}.major`, false)}
                    />
                  </div>
                  <div>
                    {label(
                      `edu-gpa-${idx}`,
                      <>
                        IPK (Skala 4.00)
                        {gpaOptional(edu.degree_level) && <span className="ml-2 font-normal text-slate-500">(Opsional)</span>}
                      </>,
                      `educations.${idx}.gpa`,
                      !gpaOptional(edu.degree_level)
                    )}
                    <input
                      id={`edu-gpa-${idx}`}
                      type="number"
                      step="0.01"
                      min="0.0"
                      max="4.0"
                      value={edu.gpa ?? ''}
                      onChange={(e) => updateEducation(idx, { gpa: e.target.value === '' ? null : parseFloat(e.target.value) })}
                      className={fieldCls(`educations.${idx}.gpa`, edu.gpa === null && !gpaOptional(edu.degree_level), 'tabular-nums')}
                    />
                    {missingHint(edu.gpa === null && !gpaOptional(edu.degree_level))}
                    {fieldErr(errors[`edu_gpa_${idx}`])}
                  </div>
                  <div>
                    {label(`edu-year-${idx}`, 'Tahun Kelulusan', `educations.${idx}.graduation_year`)}
                    <input
                      id={`edu-year-${idx}`}
                      type="number"
                      min="1980"
                      max="2035"
                      value={edu.graduation_year ?? ''}
                      onChange={(e) =>
                        updateEducation(idx, { graduation_year: e.target.value === '' ? null : parseInt(e.target.value, 10) })
                      }
                      className={fieldCls(`educations.${idx}.graduation_year`, edu.graduation_year === null, 'tabular-nums')}
                    />
                    {missingHint(edu.graduation_year === null)}
                    {fieldErr(errors[`edu_year_${idx}`])}
                  </div>
                </div>
              </div>
            ))}
          </section>

          {/* 3. Pengalaman */}
          <section id="form-pengalaman" className={sectionCls('d6')}>
            {sectionHead(
              Briefcase,
              '3. Pengalaman Kerja & Proyek',
              'Tulis semua pekerjaan, magang, atau proyek yang relevan beserta lamanya dalam bulan.',
              <button type="button" onClick={addExperience} className={addBtn}>
                <Plus aria-hidden="true" className="w-4 h-4" />
                <span>Tambah Pengalaman</span>
              </button>
            )}
            <label className="flex items-center gap-3 min-h-[44px] text-[15px] text-slate-700 cursor-pointer self-start">
              <input
                type="checkbox"
                checked={form.is_fresh_graduate}
                onChange={(e) => updateField('is_fresh_graduate', e.target.checked)}
                className="w-[18px] h-[18px] accent-accent"
              />
              <span>Saya lulusan baru (fresh graduate)</span>
            </label>

            {/* Hanya setelah CV dibaca: durasi yang tidak terbaca mudah terlewat di antara isian yang sudah terisi */}
            {usedCv && missingDurations > 0 && (
              <div role="status" className="p-4 rounded-2xl bg-amber-50 border border-amber-200 text-[15px] text-amber-900">
                <strong>
                  {missingDurations} pengalaman belum punya durasi.
                </strong>{' '}
                Durasi dinilai sebagai lama pengalaman kerja, jadi isi jumlah bulannya sesuai tanggal di CV Anda.
              </div>
            )}

            {form.experiences.length === 0 ? (
              <div className="p-5 rounded-2xl bg-slate-50 border border-dashed border-slate-300 text-center text-[15px] text-slate-600">
                Belum ada pengalaman kerja terdaftar. Jika Anda Fresh Graduate, tambahkan portofolio proyek di bawah.
              </div>
            ) : (
              form.experiences.map((exp, idx) => (
                <div key={idx} className={`${entryCls} sm:flex-row sm:gap-4`}>
                  <span
                    aria-hidden="true"
                    className="hidden sm:flex w-11 h-11 rounded-xl bg-white border border-slate-200 items-center justify-center flex-shrink-0 font-bold text-slate-700"
                  >
                    {(exp.company_name || '#').trim().slice(0, 2).toUpperCase()}
                  </span>
                  <div className="flex-1 min-w-0 flex flex-col gap-4">
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-sm font-semibold text-amber-800">Pengalaman Kerja #{idx + 1}</span>
                      <button type="button" onClick={() => removeExperience(idx)} className={removeBtn}>
                        <Trash2 aria-hidden="true" className="w-4 h-4" />
                        <span>Hapus</span>
                      </button>
                    </div>
                    <div className="grid gap-4 grid-cols-1 md:grid-cols-3">
                      <div>
                        {label(`exp-company-${idx}`, 'Nama Perusahaan / Organisasi', 'experiences')}
                        <input
                          id={`exp-company-${idx}`}
                          type="text"
                          value={exp.company_name}
                          onChange={(e) => updateExperience(idx, { company_name: e.target.value })}
                          placeholder="Nama perusahaan"
                          className={fieldCls('experiences', !exp.company_name?.trim())}
                        />
                        {fieldErr(errors[`exp_company_${idx}`])}
                      </div>
                      <div>
                        {label(`exp-title-${idx}`, 'Posisi / Jabatan')}
                        <input
                          id={`exp-title-${idx}`}
                          type="text"
                          value={exp.job_title}
                          onChange={(e) => updateExperience(idx, { job_title: e.target.value })}
                          placeholder="Jabatan"
                          className={fieldCls('experiences', !exp.job_title?.trim())}
                        />
                        {fieldErr(errors[`exp_title_${idx}`])}
                      </div>
                      <div>
                        {label(`exp-duration-${idx}`, 'Durasi Pengalaman (Bulan)')}
                        <input
                          id={`exp-duration-${idx}`}
                          type="number"
                          min="0"
                          max="600"
                          value={exp.duration_months ?? ''}
                          onChange={(e) =>
                            updateExperience(idx, { duration_months: e.target.value === '' ? null : parseInt(e.target.value, 10) })
                          }
                          className={fieldCls('experiences', exp.duration_months === null, 'tabular-nums')}
                          aria-describedby={exp.duration_months === null ? `exp-duration-hint-${idx}` : undefined}
                        />
                        {fieldErr(errors[`exp_duration_${idx}`])}
                        {exp.duration_months === null && !errors[`exp_duration_${idx}`] && (
                          <p id={`exp-duration-hint-${idx}`} className="m-0 mt-1.5 text-[13px] text-amber-800">
                            {usedCv ? 'Tidak terbaca dari CV. ' : ''}Contoh: Jan 2022 sampai Jun 2023 = 18 bulan.
                          </p>
                        )}
                      </div>
                    </div>
                    <div>
                      {label(`exp-desc-${idx}`, 'Uraian Tanggung Jawab & Pencapaian Kerja')}
                      <textarea
                        id={`exp-desc-${idx}`}
                        rows={3}
                        value={exp.job_scope_description}
                        onChange={(e) => updateExperience(idx, { job_scope_description: e.target.value })}
                        placeholder="Tugas, tanggung jawab, dan hasil kerja"
                        className={fieldCls('experiences', false, 'resize-y')}
                      />
                    </div>
                  </div>
                </div>
              ))
            )}

            <div className="pt-4 border-t border-slate-100 flex flex-col gap-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="text-[15px] font-bold text-slate-700 flex items-center gap-2">
                  <FolderGit2 aria-hidden="true" className="w-4 h-4 text-emerald-700" />
                  <span>Proyek (dianjurkan untuk lulusan baru)</span>
                </span>
                <button type="button" onClick={addPortfolio} className={addBtn}>
                  <Plus aria-hidden="true" className="w-4 h-4" />
                  <span>Tambah Proyek</span>
                </button>
              </div>

              {form.portfolios.map((port, idx) => (
                <div key={idx} className={entryCls}>
                  <div className="flex items-center justify-between">
                    <span className="text-sm font-semibold text-emerald-700">Proyek #{idx + 1}</span>
                    <button type="button" onClick={() => removePortfolio(idx)} className={removeBtn} aria-label={`Hapus proyek ${idx + 1}`}>
                      <Trash2 aria-hidden="true" className="w-4 h-4" />
                    </button>
                  </div>
                  <div className="grid gap-3 grid-cols-1 md:grid-cols-2">
                    <input
                      type="text"
                      aria-label={`Nama proyek ${idx + 1}`}
                      placeholder="Nama proyek"
                      value={port.project_name}
                      onChange={(e) => updatePortfolio(idx, { project_name: e.target.value })}
                      className="field"
                    />
                    <input
                      type="url"
                      aria-label={`Tautan proyek ${idx + 1}`}
                      placeholder="Tautan proyek (opsional)"
                      value={port.project_url || ''}
                      onChange={(e) => updatePortfolio(idx, { project_url: e.target.value })}
                      className="field"
                    />
                  </div>
                  <textarea
                    rows={2}
                    aria-label={`Peran dan hasil proyek ${idx + 1}`}
                    placeholder="Peran kamu dan hasil proyek (opsional)"
                    value={port.role_description}
                    onChange={(e) => updatePortfolio(idx, { role_description: e.target.value })}
                    className="field resize-y"
                  />
                </div>
              ))}
            </div>
          </section>

          {/* 4. Keahlian */}
          <section id="form-keahlian" className={sectionCls('d7')}>
            {sectionHead(
              Cpu,
              '4. Keahlian',
              'Keahlian teknis, alat kerja, atau kemampuan lain yang kamu kuasai.',
              fromCv('skills') ? (
                <span className="px-2 py-px rounded-full bg-blue-100 text-blue-700 text-xs font-bold">Dari CV</span>
              ) : undefined
            )}
            <TagInput
              label="Keahlian"
              tags={form.skills}
              onChange={(newTags) => updateField('skills', newTags)}
              suggestions={vacancy.key_competencies}
              required
            />
            {fieldErr(errors.skills)}
          </section>

          {/* 5. Bahasa */}
          <section id="form-bahasa" className={sectionCls('d7')}>
            {sectionHead(
              Languages,
              '5. Sertifikat Bahasa',
              'TOEFL, IELTS, TOEIC, atau sertifikasi lain, kalau ada.',
              <button type="button" onClick={addLanguage} className={addBtn}>
                <Plus aria-hidden="true" className="w-4 h-4" />
                <span>Tambah Sertifikasi</span>
              </button>
            )}
            {form.languages.length === 0 ? (
              <div className="p-5 rounded-2xl bg-slate-50 border border-dashed border-slate-300 text-center text-[15px] text-slate-600">
                Belum ada sertifikasi bahasa ditambahkan. Tekan tombol di atas jika Anda memiliki skor TOEFL/IELTS.
              </div>
            ) : (
              form.languages.map((lang, idx) => (
                <div key={idx} className={`${entryCls} md:flex-row md:flex-wrap md:items-end`}>
                  <div className="w-full md:flex-1 md:min-w-[260px]">
                    <CustomSelect
                      label="Jenis Tes"
                      options={LANGUAGE_TYPE_OPTIONS}
                      value={String(lang.test_type)}
                      onChange={(val) =>
                        updateLanguage(
                          idx,
                          val === 'OTHER'
                            ? { test_type: val, score: null }
                            : { test_type: val, test_name: null, level: null },
                        )
                      }
                    />
                  </div>
                  {lang.test_type === 'OTHER' && (
                    <div className="w-full md:flex-1 md:min-w-[220px]">
                      {label(`lang-name-${idx}`, 'Nama Sertifikasi')}
                      <input
                        id={`lang-name-${idx}`}
                        type="text"
                        maxLength={60}
                        placeholder="Contoh: JLPT, HSK, DELF"
                        value={lang.test_name ?? ''}
                        onChange={(e) => updateLanguage(idx, { test_name: e.target.value })}
                        aria-invalid={!!errors[`lang_name_${idx}`] || undefined}
                        className="field"
                      />
                      {fieldErr(errors[`lang_name_${idx}`])}
                    </div>
                  )}
                  <div className="w-full md:w-36">
                    {label(`lang-score-${idx}`, lang.test_type === 'OTHER' ? 'Skor (kalau ada)' : 'Skor Perolehan')}
                    <input
                      id={`lang-score-${idx}`}
                      type="number"
                      step="0.5"
                      value={lang.score ?? ''}
                      onChange={(e) => {
                        const parsed = parseFloat(e.target.value);
                        updateLanguage(idx, { score: Number.isNaN(parsed) ? null : parsed });
                      }}
                      aria-invalid={!!errors[`lang_score_${idx}`] || undefined}
                      className="field tabular-nums"
                    />
                    {fieldErr(errors[`lang_score_${idx}`])}
                  </div>
                  {lang.test_type === 'OTHER' && (
                    <div className="w-full md:w-36">
                      {label(`lang-level-${idx}`, 'Level (kalau ada)')}
                      <input
                        id={`lang-level-${idx}`}
                        type="text"
                        maxLength={20}
                        placeholder="Contoh: N2, B2"
                        value={lang.level ?? ''}
                        onChange={(e) => updateLanguage(idx, { level: e.target.value })}
                        className="field"
                      />
                    </div>
                  )}
                  <div className="w-full md:w-36">
                    {label(`lang-year-${idx}`, 'Tahun Tes')}
                    <input
                      id={`lang-year-${idx}`}
                      type="number"
                      value={lang.certificate_year || 2023}
                      onChange={(e) => updateLanguage(idx, { certificate_year: parseInt(e.target.value, 10) || 2023 })}
                      className="field tabular-nums"
                    />
                  </div>
                  <button
                    type="button"
                    onClick={() => removeLanguage(idx)}
                    aria-label={`Hapus sertifikat bahasa ${idx + 1}`}
                    className="self-end w-12 h-12 flex items-center justify-center rounded-xl text-slate-600 hover:text-red-700 hover:bg-red-50"
                  >
                    <Trash2 aria-hidden="true" className="w-5 h-5" />
                  </button>
                </div>
              ))
            )}
          </section>

          {/* 6. Gaji dan penempatan */}
          <section id="form-gaji" className={sectionCls('d7')}>
            {sectionHead(DollarSign, '6. Gaji & Penempatan')}
            <div className="grid gap-5 grid-cols-1 md:grid-cols-2">
              <div>
                <CurrencyInput
                  label="Gaji yang Diharapkan per Bulan (Rp)"
                  value={form.preference.expected_salary ?? 0}
                  onChange={(val) => updateField('preference', { ...form.preference, expected_salary: val })}
                  min={1000000}
                  max={100000000}
                  hint={`Kisaran gaji posisi ini: Rp ${vacancy.salary_bracket_min.toLocaleString('id-ID')} - Rp ${vacancy.salary_bracket_max.toLocaleString('id-ID')}`}
                  required
                />
                {missingHint(salaryEmpty)}
                {fieldErr(errors.expected_salary)}
              </div>
              <div className="flex flex-col gap-1.5">
                <span className="field-label !mb-0">Penempatan</span>
                <label className="p-4 rounded-xl border border-slate-200 bg-slate-50 flex items-center justify-between gap-3 cursor-pointer min-h-[64px]">
                  <span>
                    <span className="block text-[15px] font-medium text-slate-800">Bersedia ditempatkan</span>
                    <span className="block text-[13px] text-slate-600">Lokasi kerja: {vacancy.work_location}</span>
                  </span>
                  <input
                    type="checkbox"
                    checked={form.preference.willing_to_relocate}
                    onChange={(e) => updateField('preference', { ...form.preference, willing_to_relocate: e.target.checked })}
                    className="w-5 h-5 accent-accent cursor-pointer flex-shrink-0"
                  />
                </label>
              </div>
            </div>
          </section>

          {isProgram && (
            <section
              id="form-program"
              className="rv d7 p-5 sm:p-7 rounded-[20px] border border-amber-200 bg-amber-50 flex flex-col gap-5 scroll-mt-6"
            >
              <div className="flex gap-3 items-start">
                <span aria-hidden="true" className="w-10 h-10 rounded-xl bg-white text-amber-700 flex items-center justify-center flex-shrink-0">
                  <Layers className="w-5 h-5" />
                </span>
                <div>
                  <h3 tabIndex={-1} className="m-0 font-display text-[21px] font-bold text-amber-900 outline-none">
                    7. Urutan Prioritas Posisi Program (Opsional)
                  </h3>
                  <p className="m-0 mt-1 text-sm leading-relaxed text-amber-900">
                    Kamu dinilai untuk semua {programOptions.length} posisi di program ini. Kalau kamu memilih urutan
                    prioritas, pilihan pertama jadi posisi utama. Kalau tidak memilih, sistem memakai dua posisi yang
                    paling cocok.
                  </p>
                </div>
              </div>
              <div className="grid gap-4 grid-cols-1 md:grid-cols-2">
                <CustomSelect
                  label="Prioritas 1"
                  placeholder="Tidak memilih"
                  options={[
                    { value: '', label: 'Tidak memilih' },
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
                  placeholder="Tidak memilih"
                  disabled={!priority1}
                  options={[
                    { value: '', label: 'Tidak memilih' },
                    ...programOptions
                      .filter((v) => v.vacancy_id !== priority1)
                      .map((v) => ({ value: v.vacancy_id, label: v.position_title })),
                  ]}
                  value={priority2}
                  onChange={(val) => setPriority2(val)}
                />
              </div>
            </section>
          )}
        </div>
      </div>

      <div className="dock mx-[calc(50%-50vw)] -mb-16">
        <div className="max-w-[1200px] mx-auto px-4 sm:px-6 py-4 flex flex-wrap items-center justify-between gap-3">
          <p className="hidden sm:flex m-0 items-center gap-2 text-[15px] text-slate-700">
            <CheckCircle2 aria-hidden="true" className="w-5 h-5 text-emerald-600 flex-shrink-0" />
            <span>
              Setelah dikirim, kamu mendapat nomor lamaran. Status awal lamaran adalah{' '}
              <strong className="text-slate-900">Seleksi</strong>.
            </span>
          </p>
          <div className="flex items-center gap-3 w-full sm:w-auto">
            <button type="button" onClick={onBackToExtract} disabled={isSubmitting} className="btn btn-secondary flex-1 sm:flex-none">
              Batal
            </button>
            <button type="submit" disabled={isSubmitting} className="btn btn-primary flex-[2] sm:flex-none">
              {isSubmitting ? (
                <>
                  <span aria-hidden="true" className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                  <span>Mengirim...</span>
                </>
              ) : (
                <span>Kirim Lamaran</span>
              )}
            </button>
          </div>
        </div>
      </div>
    </form>
  );
};
