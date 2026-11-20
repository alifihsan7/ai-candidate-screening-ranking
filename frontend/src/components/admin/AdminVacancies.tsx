import React, { useEffect, useState } from 'react';
import { Plus, Pencil, RefreshCw, ArrowLeft, AlertTriangle, Archive, ArchiveRestore, Trash2 } from 'lucide-react';
import type { AdminVacancyView, JobPositionRequirement, VacancyInput } from '../../types';
import {
  archiveVacancy,
  createVacancy,
  deleteVacancy,
  fetchAdminVacancies,
  reassessAllForVacancy,
  updateVacancy,
} from '../../services/api';
import { TagInput, type PasteHeading } from '../ui/TagInput';
import { CampusTagInput } from '../ui/CampusInput';
import { CustomSelect } from '../ui/CustomSelect';
import { CurrencyInput } from '../ui/CurrencyInput';
import { ConfirmDialog } from '../ui/ConfirmDialog';

const EDUCATION_OPTIONS = [
  { value: 'SEMUA_JENJANG', label: 'Semua jenjang' },
  { value: 'SMA/SMK', label: 'SMA / SMK' },
  { value: 'D3', label: 'D3' },
  { value: 'D4/S1', label: 'D4 / S1' },
  { value: 'S2', label: 'S2' },
  { value: 'S3', label: 'S3' },
];

const WORK_MODEL_OPTIONS = [
  { value: 'WFO', label: 'WFO' },
  { value: 'HYBRID', label: 'Hybrid' },
  { value: 'REMOTE', label: 'Remote' },
];

const WEIGHT_FIELDS = [
  { key: 'skills', label: 'Keahlian & Kompetensi' },
  { key: 'experience', label: 'Pengalaman Kerja' },
  { key: 'education', label: 'Pendidikan & IPK' },
  { key: 'preference', label: 'Preferensi & Kondisi Kerja' },
] as const;

type WeightKey = (typeof WEIGHT_FIELDS)[number]['key'];

interface Draft {
  vacancy_id: string;
  position_title: string;
  is_open: boolean;
  is_program_vacancy: boolean;
  program_id: string;
  sort_order: string;
  required_education_level: string;
  minimum_gpa: string;
  recommended_majors: string[];
  required_experience_months: string;
  experience_requirements: string[];
  key_competencies: string[];
  key_qualifications: string[];
  work_location: string;
  work_model: string;
  salary_bracket_min: number;
  salary_bracket_max: number;
  weights: Record<WeightKey, string>;
  tier_1: string[];
  tier_2: string[];
  tier_3: string[];
}

// Judul bagian yang dikenali saat menempel teks lowongan ke kolom Kualifikasi
const QUALIFICATION_HEADINGS: Record<string, PasteHeading> = {
  kualifikasi: {},
  'kualifikasi utama': {},
  'ringkasan peran': { skip: true },
  'tanggung jawab': { prefix: 'Tanggung jawab: ' },
  'nilai tambah': { prefix: 'Nilai tambah: ' },
};

const EMPTY: Draft = {
  vacancy_id: '',
  position_title: '',
  is_open: true,
  is_program_vacancy: false,
  program_id: '',
  sort_order: '',
  required_education_level: 'D4/S1',
  minimum_gpa: '3.00',
  recommended_majors: [],
  required_experience_months: '0',
  experience_requirements: [],
  key_competencies: [],
  key_qualifications: [],
  work_location: '',
  work_model: 'WFO',
  salary_bracket_min: 0,
  salary_bracket_max: 0,
  // Bobot default Rule Screening Bagian 2
  weights: { skills: '40', experience: '35', education: '15', preference: '10' },
  tier_1: [],
  tier_2: [],
  tier_3: [],
};

function toDraft(v: JobPositionRequirement, sortOrder: number | null): Draft {
  const w = v.weights ?? { weight_skills: 0.4, weight_experience: 0.35, weight_education: 0.15, weight_preference: 0.1 };
  return {
    vacancy_id: v.vacancy_id,
    position_title: v.position_title,
    is_open: v.is_open ?? true,
    is_program_vacancy: Boolean(v.is_program_vacancy),
    program_id: v.program_id ?? '',
    sort_order: sortOrder === null ? '' : String(sortOrder),
    required_education_level: String(v.required_education_level),
    minimum_gpa: String(v.minimum_gpa),
    recommended_majors: v.recommended_majors ?? [],
    required_experience_months: String(v.required_experience_months ?? 0),
    experience_requirements: v.experience_requirements ?? [],
    key_competencies: v.key_competencies ?? [],
    key_qualifications: v.key_qualifications ?? [],
    work_location: v.work_location,
    work_model: String(v.work_model),
    salary_bracket_min: v.salary_bracket_min,
    salary_bracket_max: v.salary_bracket_max,
    weights: {
      skills: String(Math.round(w.weight_skills * 100)),
      experience: String(Math.round(w.weight_experience * 100)),
      education: String(Math.round(w.weight_education * 100)),
      preference: String(Math.round(w.weight_preference * 100)),
    },
    tier_1: v.campus_tiers?.tier_1_institutions ?? [],
    tier_2: v.campus_tiers?.tier_2_institutions ?? [],
    tier_3: v.campus_tiers?.tier_3_institutions ?? [],
  };
}

function weightTotal(d: Draft): number {
  return WEIGHT_FIELDS.reduce((sum, { key }) => sum + (Number(d.weights[key]) || 0), 0);
}

function toInput(d: Draft): VacancyInput {
  return {
    vacancy_id: d.vacancy_id,
    position_title: d.position_title.trim(),
    is_open: d.is_open,
    is_program_vacancy: d.is_program_vacancy,
    program_id: d.is_program_vacancy ? d.program_id.trim() : null,
    sort_order: d.sort_order === '' ? null : Number(d.sort_order),
    required_education_level: d.required_education_level,
    minimum_gpa: Number(d.minimum_gpa),
    recommended_majors: d.recommended_majors,
    required_experience_months: Number(d.required_experience_months) || 0,
    experience_requirements: d.experience_requirements,
    key_competencies: d.key_competencies,
    key_qualifications: d.key_qualifications,
    work_location: d.work_location.trim(),
    work_model: d.work_model,
    salary_bracket_min: d.salary_bracket_min,
    salary_bracket_max: d.salary_bracket_max,
    weights: {
      weight_skills: Number(d.weights.skills) / 100,
      weight_experience: Number(d.weights.experience) / 100,
      weight_education: Number(d.weights.education) / 100,
      weight_preference: Number(d.weights.preference) / 100,
    },
    campus_tiers: d.is_program_vacancy
      ? { tier_1_institutions: [], tier_2_institutions: [], tier_3_institutions: [] }
      : { tier_1_institutions: d.tier_1, tier_2_institutions: d.tier_2, tier_3_institutions: d.tier_3 },
  };
}

const inputClass =
  'field';
const labelClass = 'field-label';
const sectionClass = 'card lift-soft p-5 sm:p-7 space-y-4';

interface AdminVacanciesProps {
  onVacanciesChanged: () => void;
}

export const AdminVacancies: React.FC<AdminVacanciesProps> = ({ onVacanciesChanged }) => {
  const [rows, setRows] = useState<AdminVacancyView[]>([]);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [editing, setEditing] = useState<{ draft: Draft; isNew: boolean } | null>(null);
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);
  const [notice, setNotice] = useState<{ text: string; warnings: string[]; staleVacancy?: string } | null>(null);
  const [removing, setRemoving] = useState<{ row: AdminVacancyView; mode: 'archive' | 'delete' } | null>(null);
  const [typedTitle, setTypedTitle] = useState('');
  const [removeBusy, setRemoveBusy] = useState(false);
  const [removeError, setRemoveError] = useState<string | null>(null);
  const [showArchive, setShowArchive] = useState(false);

  const load = async () => {
    try {
      setRows(await fetchAdminVacancies());
      setLoadError(null);
    } catch (err: unknown) {
      setLoadError(err instanceof Error ? err.message : 'Gagal memuat lowongan.');
    }
  };

  useEffect(() => {
    let cancelled = false;
    fetchAdminVacancies()
      .then((data) => {
        if (!cancelled) setRows(data);
      })
      .catch((err: unknown) => {
        if (!cancelled) setLoadError(err instanceof Error ? err.message : 'Gagal memuat lowongan.');
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const openRemove = (row: AdminVacancyView, mode: 'archive' | 'delete') => {
    setNotice(null);
    setTypedTitle('');
    setRemoveError(null);
    setRemoving({ row, mode });
  };

  const closeRemove = () => {
    if (!removeBusy) setRemoving(null);
  };

  const doArchive = async (row: AdminVacancyView, archived: boolean) => {
    setRemoveBusy(true);
    setRemoveError(null);
    try {
      await archiveVacancy(row.vacancy.vacancy_id, archived);
      setNotice({
        text: archived
          ? `${row.vacancy.position_title} diarsipkan. Lowongan ditutup untuk pelamar dan data kandidatnya tetap tersimpan.`
          : `${row.vacancy.position_title} dipulihkan dari arsip. Lowongan masih tertutup; buka lagi lewat Ubah.`,
        warnings: [],
      });
      setRemoving(null);
      await load();
      onVacanciesChanged();
    } catch (err: unknown) {
      setRemoveError(err instanceof Error ? err.message : 'Aksi gagal.');
    } finally {
      setRemoveBusy(false);
    }
  };

  const doDelete = async (row: AdminVacancyView) => {
    setRemoveBusy(true);
    setRemoveError(null);
    try {
      const res = await deleteVacancy(row.vacancy.vacancy_id, typedTitle);
      setNotice({
        text: `${row.vacancy.position_title} dihapus permanen, beserta ${res.applications_deleted} lamaran.`,
        warnings: [],
      });
      setRemoving(null);
      await load();
      onVacanciesChanged();
    } catch (err: unknown) {
      setRemoveError(err instanceof Error ? err.message : 'Gagal menghapus lowongan.');
    } finally {
      setRemoveBusy(false);
    }
  };

  const update = (patch: Partial<Draft>) =>
    setEditing((prev) => (prev ? { ...prev, draft: { ...prev.draft, ...patch } } : prev));

  const save = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editing) return;
    const { draft, isNew } = editing;
    if (weightTotal(draft) !== 100) {
      setFormError('Total bobot empat kriteria harus 100%.');
      return;
    }
    if (draft.key_competencies.length === 0) {
      setFormError('Isi minimal satu kompetensi kunci.');
      return;
    }
    setSaving(true);
    setFormError(null);
    try {
      const result = isNew
        ? await createVacancy(toInput(draft))
        : await updateVacancy(draft.vacancy_id, toInput(draft));
      const parts = [`Lowongan ${result.vacancy.position_title} disimpan.`];
      if (result.marked_stale > 0) {
        parts.push(`${result.marked_stale} skor kandidat ditandai usang karena persyaratan berubah.`);
      }
      setNotice({
        text: parts.join(' '),
        warnings: result.warnings,
        staleVacancy: result.marked_stale > 0 ? result.vacancy.vacancy_id : undefined,
      });
      setEditing(null);
      await load();
      onVacanciesChanged();
    } catch (err: unknown) {
      setFormError(err instanceof Error ? err.message : 'Gagal menyimpan lowongan.');
    } finally {
      setSaving(false);
    }
  };

  const reassessAll = async (vacancyId: string) => {
    try {
      const res = await reassessAllForVacancy(vacancyId);
      setNotice({ text: `${res.reassessed} kandidat sedang dinilai ulang.`, warnings: [] });
      await load();
    } catch (err: unknown) {
      setNotice({ text: err instanceof Error ? err.message : 'Gagal menilai ulang.', warnings: [] });
    }
  };

  if (editing) {
    const d = editing.draft;
    const total = weightTotal(d);
    return (
      <form onSubmit={save} className="space-y-6">
        <div className="rv d2 card card-raised p-5 sm:p-7 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <button
              type="button"
              onClick={() => setEditing(null)}
              className="inline-flex items-center gap-1.5 min-h-[44px] text-[15px] text-[#2563EB] font-semibold"
            >
              <ArrowLeft className="w-3.5 h-3.5" />
              <span>Kembali ke daftar lowongan</span>
            </button>
            <h1 className="m-0 font-display text-[26px] sm:text-[30px] font-extrabold tracking-[-0.02em] text-[#0F172A]">
              {editing.isNew ? 'Lowongan baru' : `Ubah lowongan ${d.vacancy_id}`}
            </h1>
          </div>
          <label className="inline-flex items-center gap-2 text-sm font-semibold text-[#334155]">
            <input
              type="checkbox"
              checked={d.is_open}
              onChange={(e) => update({ is_open: e.target.checked })}
              className="w-4 h-4"
            />
            <span>Dibuka untuk pelamar</span>
          </label>
        </div>

        <section className={sectionClass}>
          <h2 className="m-0 font-display text-lg font-bold text-[#0F172A]">Posisi</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label htmlFor="adm-title" className={labelClass}>Nama posisi *</label>
              <input id="adm-title" required value={d.position_title} onChange={(e) => update({ position_title: e.target.value })} className={inputClass} />
            </div>
            <div>
              <label htmlFor="adm-id" className={labelClass}>ID lowongan</label>
              <input
                id="adm-id"
                value={d.vacancy_id}
                disabled={!editing.isNew}
                placeholder="Kosongkan agar dibuat otomatis"
                onChange={(e) => update({ vacancy_id: e.target.value })}
                className={`${inputClass} disabled:bg-[#F1F5F9] disabled:text-[#64748B]`}
              />
            </div>
            <div>
              <label htmlFor="adm-location" className={labelClass}>Lokasi *</label>
              <input id="adm-location" required value={d.work_location} onChange={(e) => update({ work_location: e.target.value })} className={inputClass} />
            </div>
            <CustomSelect label="Model kerja" options={WORK_MODEL_OPTIONS} value={d.work_model} onChange={(val) => update({ work_model: val })} />
            <CurrencyInput label="Gaji minimum (IDR)" value={d.salary_bracket_min} onChange={(val) => update({ salary_bracket_min: val })} required />
            <CurrencyInput label="Gaji maksimum (IDR)" value={d.salary_bracket_max} onChange={(val) => update({ salary_bracket_max: val })} required />
          </div>
        </section>

        <section className={sectionClass}>
          <h2 className="m-0 font-display text-lg font-bold text-[#0F172A]">Persyaratan</h2>
          <p className="text-sm text-[#475569]">
            Semua persyaratan menjadi bahan pertimbangan penilaian, bukan syarat gugur (Rule Screening Bagian 3).
          </p>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <CustomSelect label="Pendidikan minimum" options={EDUCATION_OPTIONS} value={d.required_education_level} onChange={(val) => update({ required_education_level: val })} />
            <div>
              <label htmlFor="adm-gpa" className={labelClass}>IPK minimum</label>
              <input id="adm-gpa" type="number" step="0.01" min="0" max="4" value={d.minimum_gpa} onChange={(e) => update({ minimum_gpa: e.target.value })} className={inputClass} />
            </div>
            <div>
              <label htmlFor="adm-exp" className={labelClass}>Pengalaman dibutuhkan (bulan)</label>
              <input id="adm-exp" type="number" min="0" value={d.required_experience_months} onChange={(e) => update({ required_experience_months: e.target.value })} className={inputClass} />
            </div>
          </div>
          <TagInput label="Jurusan yang direkomendasikan" tags={d.recommended_majors} onChange={(tags) => update({ recommended_majors: tags })} placeholder="Ketik jurusan lalu Enter" countNoun="jurusan" />
          <TagInput label="Kompetensi kunci *" tags={d.key_competencies} onChange={(tags) => update({ key_competencies: tags })} placeholder="Ketik kompetensi lalu Enter" countNoun="kompetensi" />
          <TagInput label="Pengalaman yang dibutuhkan" tags={d.experience_requirements} onChange={(tags) => update({ experience_requirements: tags })} placeholder="Ketik pengalaman lalu Enter" countNoun="pengalaman" />
          <TagInput label="Kualifikasi" tags={d.key_qualifications} onChange={(tags) => update({ key_qualifications: tags })} placeholder="Ketik kualifikasi lalu Enter, atau tempel beberapa baris" countNoun="kualifikasi" pasteHeadings={QUALIFICATION_HEADINGS} hint='Tempel teks lowongan lengkap: judul "Tanggung jawab" dan "Nilai tambah" otomatis jadi awalan tiap butir, "Ringkasan peran" dilewati.' />
        </section>

        <section className={sectionClass}>
          <div className="flex items-baseline justify-between gap-3">
            <h2 className="m-0 font-display text-lg font-bold text-[#0F172A]">Bobot kriteria</h2>
            <span className={`text-sm font-mono font-bold ${total === 100 ? 'text-[#047857]' : 'text-[#B91C1C]'}`}>
              Total {total}%{total === 100 ? '' : ' (harus 100%)'}
            </span>
          </div>
          <p className="text-sm text-[#475569]">
            Bobot dipakai sebagai pedoman bagi model AI saat menentukan skor akhir (Rule Screening Bagian 2).
          </p>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            {WEIGHT_FIELDS.map(({ key, label }) => (
              <div key={key}>
                <label htmlFor={`adm-w-${key}`} className={labelClass}>{label} (%)</label>
                <input
                  id={`adm-w-${key}`}
                  type="number"
                  min="0"
                  max="100"
                  value={d.weights[key]}
                  onChange={(e) => update({ weights: { ...d.weights, [key]: e.target.value } })}
                  className={`${inputClass} font-mono`}
                />
              </div>
            ))}
          </div>
        </section>

        <section className={sectionClass}>
          <h2 className="m-0 font-display text-lg font-bold text-[#0F172A]">Lowongan program (multi-posisi)</h2>
          <label className="inline-flex items-center gap-2 text-sm font-semibold text-[#334155]">
            <input type="checkbox" checked={d.is_program_vacancy} onChange={(e) => update({ is_program_vacancy: e.target.checked })} className="w-4 h-4" />
            <span>Posisi ini salah satu opsi dalam program</span>
          </label>
          {d.is_program_vacancy && (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label htmlFor="adm-program" className={labelClass}>ID program *</label>
                <input id="adm-program" required value={d.program_id} onChange={(e) => update({ program_id: e.target.value })} placeholder="Sama untuk semua opsi satu program" className={inputClass} />
              </div>
              <div>
                <label htmlFor="adm-order" className={labelClass}>Urutan opsi</label>
                <input id="adm-order" type="number" min="0" value={d.sort_order} onChange={(e) => update({ sort_order: e.target.value })} className={inputClass} />
                <p className="mt-1 text-[13px] text-[#475569]">Dipakai untuk memutus skor seri saat sistem menetapkan prioritas.</p>
              </div>
            </div>
          )}
        </section>

        <section className={sectionClass}>
          <h2 className="m-0 font-display text-lg font-bold text-[#0F172A]">Target Pendidikan (tier kampus)</h2>
          {d.is_program_vacancy ? (
            <p className="text-sm text-[#475569]">Lowongan program tidak memakai tier kampus.</p>
          ) : (
            <>
              <p className="text-sm text-[#475569]">
                Kosongkan ketiganya bila nama kampus tidak boleh berpengaruh pada skor. Kampus di luar daftar mendapat nilai dasar.
              </p>
              <CampusTagInput label="Tier 1" tags={d.tier_1} onChange={(tags) => update({ tier_1: tags })} />
              <CampusTagInput label="Tier 2" tags={d.tier_2} onChange={(tags) => update({ tier_2: tags })} />
              <CampusTagInput label="Tier 3" tags={d.tier_3} onChange={(tags) => update({ tier_3: tags })} />
            </>
          )}
        </section>

        {formError && (
          <p role="alert" className="p-3 rounded-lg bg-[#FEF2F2] border border-[#FECACA] text-sm text-[#B91C1C]">
            {formError}
          </p>
        )}

        <div className="flex justify-end gap-2">
          <button type="button" onClick={() => setEditing(null)} className="btn btn-secondary btn-sm">
            Batal
          </button>
          <button
            type="submit"
            disabled={saving || total !== 100}
            className="btn btn-primary btn-lg"
          >
            {saving ? 'Menyimpan…' : 'Simpan lowongan'}
          </button>
        </div>
      </form>
    );
  }

  const activeRows = rows.filter((r) => !r.vacancy.is_archived);
  const archivedRows = rows.filter((r) => r.vacancy.is_archived);

  return (
    <div className="space-y-6">
      <div className="rv d2 card card-raised p-5 sm:p-7 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="m-0 font-display text-[26px] sm:text-[30px] font-extrabold tracking-[-0.02em] text-[#0F172A]">Kelola Lowongan</h1>
          <p className="text-sm text-[#475569]">Persyaratan, bobot kriteria, dan tier kampus per posisi.</p>
        </div>
        <button
          type="button"
          onClick={() => {
            setNotice(null);
            setFormError(null);
            setEditing({ draft: { ...EMPTY }, isNew: true });
          }}
          className="btn btn-primary"
        >
          <Plus className="w-4 h-4" />
          <span>Tambah lowongan</span>
        </button>
      </div>

      {notice && (
        <div className="p-4 rounded-2xl border border-[#A7F3D0] bg-[#ECFDF5] text-sm text-[#047857] space-y-2" role="status">
          <p>{notice.text}</p>
          {notice.warnings.length > 0 && (
            <ul className="space-y-1 text-[#B45309]">
              {notice.warnings.map((w, i) => (
                <li key={i} className="flex gap-1.5">
                  <AlertTriangle className="w-3.5 h-3.5 flex-shrink-0 mt-0.5" />
                  <span>{w}</span>
                </li>
              ))}
            </ul>
          )}
          {notice.staleVacancy && (
            <button
              type="button"
              onClick={() => reassessAll(notice.staleVacancy!)}
              className="btn btn-primary btn-sm"
            >
              <RefreshCw className="w-3.5 h-3.5" />
              <span>Nilai ulang kandidat lowongan ini</span>
            </button>
          )}
        </div>
      )}

      {loadError && <p role="alert" className="text-sm text-[#B91C1C]">{loadError}</p>}

      <div className="overflow-x-auto card !rounded-[18px]">
        <table className="w-full text-left text-[15px]">
          <thead className="text-[13px] font-semibold text-[#475569] border-b border-[#E2E8F0]">
            <tr>
              <th scope="col" className="py-3.5 px-4 sm:px-5">Posisi</th>
              <th scope="col" className="py-3.5 px-4 sm:px-5">Jenis</th>
              <th scope="col" className="py-3.5 px-4 sm:px-5" title="Keahlian / Pengalaman / Pendidikan / Preferensi">Bobot</th>
              <th scope="col" className="py-3.5 px-4 sm:px-5">Kandidat</th>
              <th scope="col" className="py-3.5 px-4 sm:px-5">Status</th>
              <th scope="col" className="py-3.5 px-4 sm:px-5 text-right">Aksi</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#F1F5F9]">
            {activeRows.map((row) => {
              const { vacancy: v, sort_order, application_count, stale_count } = row;
              const w = v.weights;
              return (
                <tr key={v.vacancy_id} className="hover:bg-[#F8FAFC] transition-colors">
                  <td className="py-3.5 px-4 sm:px-5">
                    <p className="font-semibold text-[#0F172A]">{v.position_title}</p>
                    <p className="text-[13px] font-mono text-[#475569]">{v.vacancy_id}</p>
                  </td>
                  <td className="py-3.5 px-4 sm:px-5 text-sm text-[#334155]">
                    {v.is_program_vacancy ? `Program ${v.program_id}` : 'Reguler'}
                  </td>
                  <td className="py-3.5 px-4 sm:px-5 text-sm font-mono text-[#334155]">
                    {w
                      ? [w.weight_skills, w.weight_experience, w.weight_education, w.weight_preference]
                          .map((x) => Math.round(x * 100))
                          .join(' / ')
                      : '40 / 35 / 15 / 10'}
                  </td>
                  <td className="py-3.5 px-4 sm:px-5 text-sm text-[#334155]">
                    {application_count}
                    {stale_count > 0 && (
                      <span className="ml-2 px-1.5 py-0.5 rounded bg-[#FFFBEB] border border-[#FDE68A] text-[#B45309]">
                        {stale_count} usang
                      </span>
                    )}
                  </td>
                  <td className="py-3.5 px-4 sm:px-5 text-sm">
                    {v.is_open ?? true ? (
                      <span className="text-[#047857] font-semibold">Dibuka</span>
                    ) : (
                      <span className="text-[#64748B] font-semibold">Ditutup</span>
                    )}
                  </td>
                  <td className="py-3.5 px-4 sm:px-5">
                    <div className="flex flex-wrap justify-end gap-2">
                      {stale_count > 0 && (
                        <button
                          type="button"
                          onClick={() => reassessAll(v.vacancy_id)}
                          className="btn btn-secondary btn-sm !min-h-[40px] !px-3"
                        >
                          <RefreshCw className="w-3.5 h-3.5" />
                          <span>Nilai ulang</span>
                        </button>
                      )}
                      <button
                        type="button"
                        onClick={() => {
                          setNotice(null);
                          setFormError(null);
                          setEditing({ draft: toDraft(v, sort_order), isNew: false });
                        }}
                        aria-label={`Ubah ${v.position_title}`}
                        className="btn btn-secondary btn-sm !min-h-[40px] !px-3"
                      >
                        <Pencil className="w-3.5 h-3.5" />
                        <span>Ubah</span>
                      </button>
                      <button
                        type="button"
                        onClick={() => openRemove(row, 'archive')}
                        aria-haspopup="dialog"
                        aria-label={`Arsipkan ${v.position_title}`}
                        className="btn btn-secondary btn-sm !min-h-[40px] !px-3"
                      >
                        <Archive className="w-3.5 h-3.5" />
                        <span>Arsipkan</span>
                      </button>
                      <button
                        type="button"
                        onClick={() => openRemove(row, 'delete')}
                        aria-haspopup="dialog"
                        aria-label={`Hapus ${v.position_title}`}
                        className="btn btn-secondary btn-sm !min-h-[40px] !px-3 !text-red-700"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                        <span>Hapus</span>
                      </button>
                    </div>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      {archivedRows.length > 0 && (
        <section className="space-y-3" aria-labelledby="arsip-judul">
          <div className="flex items-center justify-between gap-3">
            <h2 id="arsip-judul" className="m-0 font-display text-lg font-bold text-[#0F172A]">
              Arsip ({archivedRows.length})
            </h2>
            <button
              type="button"
              onClick={() => setShowArchive((s) => !s)}
              aria-expanded={showArchive}
              className="btn btn-secondary btn-sm !min-h-[40px] !px-3"
            >
              {showArchive ? 'Sembunyikan' : 'Tampilkan'}
            </button>
          </div>
          {showArchive && (
            <div className="overflow-x-auto card !rounded-[18px]">
              <table className="w-full text-left text-[15px]">
                <thead className="text-[13px] font-semibold text-[#475569] border-b border-[#E2E8F0]">
                  <tr>
                    <th scope="col" className="py-3.5 px-4 sm:px-5">Posisi</th>
                    <th scope="col" className="py-3.5 px-4 sm:px-5">Kandidat</th>
                    <th scope="col" className="py-3.5 px-4 sm:px-5 text-right">Aksi</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#F1F5F9]">
                  {archivedRows.map((row) => (
                    <tr key={row.vacancy.vacancy_id} className="hover:bg-[#F8FAFC] transition-colors">
                      <td className="py-3.5 px-4 sm:px-5">
                        <p className="font-semibold text-[#0F172A]">{row.vacancy.position_title}</p>
                        <p className="text-[13px] font-mono text-[#475569]">{row.vacancy.vacancy_id}</p>
                      </td>
                      <td className="py-3.5 px-4 sm:px-5 text-sm text-[#334155]">{row.application_count}</td>
                      <td className="py-3.5 px-4 sm:px-5">
                        <div className="flex flex-wrap justify-end gap-2">
                          <button
                            type="button"
                            disabled={removeBusy}
                            onClick={() => doArchive(row, false)}
                            aria-label={`Pulihkan ${row.vacancy.position_title}`}
                            className="btn btn-secondary btn-sm !min-h-[40px] !px-3"
                          >
                            <ArchiveRestore className="w-3.5 h-3.5" />
                            <span>Pulihkan</span>
                          </button>
                          <button
                            type="button"
                            onClick={() => openRemove(row, 'delete')}
                            aria-haspopup="dialog"
                            aria-label={`Hapus ${row.vacancy.position_title}`}
                            className="btn btn-secondary btn-sm !min-h-[40px] !px-3 !text-red-700"
                          >
                            <Trash2 className="w-3.5 h-3.5" />
                            <span>Hapus</span>
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      )}

      {removing && removing.mode === 'archive' && (
        <ConfirmDialog title="Arsipkan lowongan?" onClose={closeRemove}>
          <p className="m-0 text-[15px] leading-relaxed text-slate-700">
            <strong>{removing.row.vacancy.position_title}</strong> akan ditutup untuk pelamar dan disembunyikan dari daftar ini.
            Data {removing.row.application_count} kandidat tetap tersimpan, dan lowongan bisa dipulihkan kapan saja dari bagian Arsip.
          </p>
          {removeError && (
            <p role="alert" className="m-0 p-3 rounded-lg bg-red-50 border border-red-200 text-sm text-red-700">{removeError}</p>
          )}
          <div className="flex flex-wrap justify-end gap-2">
            <button type="button" onClick={closeRemove} disabled={removeBusy} className="btn btn-secondary btn-sm">Batal</button>
            <button type="button" onClick={() => doArchive(removing.row, true)} disabled={removeBusy} className="btn btn-primary btn-sm">
              {removeBusy ? 'Mengarsipkan…' : 'Arsipkan'}
            </button>
          </div>
        </ConfirmDialog>
      )}

      {removing && removing.mode === 'delete' && (() => {
        const { row } = removing;
        const title = row.vacancy.position_title;
        const blocked = !!row.vacancy.is_program_vacancy && row.application_count > 0;
        const matches = typedTitle.trim() === title.trim();
        return (
          <ConfirmDialog title="Hapus lowongan permanen?" onClose={closeRemove}>
            <div className="p-3.5 rounded-xl bg-red-50 border border-red-200 text-[15px] leading-relaxed text-red-800">
              <strong>{title}</strong> dan <strong>{row.application_count} lamaran</strong> di dalamnya (formulir, CV, data
              pribadi, dan penilaian) akan dihapus permanen. Ini tidak bisa dibatalkan.
            </div>
            {blocked ? (
              <p className="m-0 text-sm text-slate-700">
                Lowongan program yang sudah punya lamaran tidak bisa dihapus. Arsipkan saja supaya data kandidatnya tetap aman.
              </p>
            ) : (
              <>
                {row.application_count > 0 && !row.vacancy.is_archived && (
                  <p className="m-0 text-sm text-slate-700">
                    Kalau datanya mungkin masih dibutuhkan, lebih aman diarsipkan: lowongan ditutup dan disembunyikan, tapi data tetap ada.
                  </p>
                )}
                <div>
                  <label htmlFor="konfirmasi-nama" className="field-label">
                    Ketik nama lowongan untuk melanjutkan
                  </label>
                  <input
                    id="konfirmasi-nama"
                    type="text"
                    value={typedTitle}
                    onChange={(e) => setTypedTitle(e.target.value)}
                    placeholder={title}
                    autoComplete="off"
                    className="field"
                  />
                </div>
              </>
            )}
            {removeError && (
              <p role="alert" className="m-0 p-3 rounded-lg bg-red-50 border border-red-200 text-sm text-red-700">{removeError}</p>
            )}
            <div className="flex flex-wrap justify-end gap-2">
              <button type="button" onClick={closeRemove} disabled={removeBusy} className="btn btn-secondary btn-sm">Batal</button>
              {!row.vacancy.is_archived && (
                <button type="button" onClick={() => doArchive(row, true)} disabled={removeBusy} className="btn btn-secondary btn-sm">
                  <Archive className="w-3.5 h-3.5" />
                  <span>Arsipkan saja</span>
                </button>
              )}
              {!blocked && (
                <button
                  type="button"
                  onClick={() => doDelete(row)}
                  disabled={!matches || removeBusy}
                  className="btn btn-sm !bg-red-700 !text-white hover:!bg-red-800 disabled:!opacity-50"
                >
                  {removeBusy ? 'Menghapus…' : 'Hapus permanen'}
                </button>
              )}
            </div>
          </ConfirmDialog>
        );
      })()}
    </div>
  );
};
