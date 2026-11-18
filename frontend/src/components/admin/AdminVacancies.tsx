import React, { useEffect, useState } from 'react';
import { Plus, Pencil, RefreshCw, ArrowLeft, AlertTriangle } from 'lucide-react';
import type { AdminVacancyView, JobPositionRequirement, VacancyInput } from '../../types';
import {
  createVacancy,
  fetchAdminVacancies,
  reassessAllForVacancy,
  updateCampusTiers,
  updateVacancy,
} from '../../services/api';
import { TagInput } from '../ui/TagInput';
import { CampusTagInput } from '../ui/CampusInput';
import { CustomSelect } from '../ui/CustomSelect';
import { CurrencyInput } from '../ui/CurrencyInput';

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
  'w-full px-3 py-2 rounded-lg bg-[#FCFDFC] border border-[#D5DFD9] text-sm text-[#13221C] focus:border-[#1B4938] outline-none';
const labelClass = 'block text-xs font-semibold text-[#2D4439] mb-1';
const sectionClass = 'p-5 rounded-xl border border-[#D5DFD9] bg-[#FCFDFC] space-y-4';

interface AdminVacanciesProps {
  onVacanciesChanged: () => void;
  // Rule Bagian 4.3: HR hanya mengisi tier kampus; persyaratan lain dan bobot hanya admin
  canEditAll: boolean;
}

export const AdminVacancies: React.FC<AdminVacanciesProps> = ({ onVacanciesChanged, canEditAll }) => {
  const [rows, setRows] = useState<AdminVacancyView[]>([]);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [editing, setEditing] = useState<{ draft: Draft; isNew: boolean } | null>(null);
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);
  const [notice, setNotice] = useState<{ text: string; warnings: string[]; staleVacancy?: string } | null>(null);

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

  const update = (patch: Partial<Draft>) =>
    setEditing((prev) => (prev ? { ...prev, draft: { ...prev.draft, ...patch } } : prev));

  const save = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editing) return;
    const { draft, isNew } = editing;
    if (canEditAll && weightTotal(draft) !== 100) {
      setFormError('Total bobot empat kriteria harus 100%.');
      return;
    }
    if (canEditAll && draft.key_competencies.length === 0) {
      setFormError('Isi minimal satu kompetensi kunci.');
      return;
    }
    setSaving(true);
    setFormError(null);
    try {
      const result = !canEditAll
        ? await updateCampusTiers(draft.vacancy_id, {
            tier_1_institutions: draft.tier_1,
            tier_2_institutions: draft.tier_2,
            tier_3_institutions: draft.tier_3,
          })
        : isNew
          ? await createVacancy(toInput(draft))
          : await updateVacancy(draft.vacancy_id, toInput(draft));
      const parts = [
        canEditAll
          ? `Lowongan ${result.vacancy.position_title} disimpan.`
          : `Tier kampus ${result.vacancy.position_title} disimpan.`,
      ];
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
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-[#D5DFD9] pb-3">
          <div>
            <button
              type="button"
              onClick={() => setEditing(null)}
              className="inline-flex items-center gap-1.5 text-xs text-[#1B4938] font-semibold mb-1"
            >
              <ArrowLeft className="w-3.5 h-3.5" />
              <span>Kembali ke daftar lowongan</span>
            </button>
            <h1 className="text-xl font-bold text-[#13221C]">
              {editing.isNew ? 'Lowongan baru' : canEditAll ? `Ubah lowongan ${d.vacancy_id}` : `${d.position_title} (${d.vacancy_id})`}
            </h1>
          </div>
          <label className={`inline-flex items-center gap-2 text-xs font-semibold text-[#2D4439] ${canEditAll ? '' : 'opacity-60'}`}>
            <input
              type="checkbox"
              checked={d.is_open}
              disabled={!canEditAll}
              onChange={(e) => update({ is_open: e.target.checked })}
              className="w-4 h-4"
            />
            <span>Dibuka untuk pelamar</span>
          </label>
        </div>

        {!canEditAll && (
          <p className="p-3 rounded-lg border border-[#BBE5CD] bg-[#EBF6EF] text-xs text-[#124B2E]">
            Akun HR bisa mengubah Target Pendidikan (tier kampus) di bagian bawah. Persyaratan lain dan bobot hanya bisa
            diubah admin.
          </p>
        )}

        <fieldset disabled={!canEditAll} className="space-y-6 min-w-0 disabled:opacity-70">
        <section className={sectionClass}>
          <h2 className="text-sm font-bold text-[#13221C]">Posisi</h2>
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
                className={`${inputClass} disabled:bg-[#EBF1EE] disabled:text-[#768F83]`}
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
          <h2 className="text-sm font-bold text-[#13221C]">Persyaratan</h2>
          <p className="text-xs text-[#385145]">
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
          <TagInput label="Kualifikasi" tags={d.key_qualifications} onChange={(tags) => update({ key_qualifications: tags })} placeholder="Ketik kualifikasi lalu Enter" countNoun="kualifikasi" />
        </section>

        <section className={sectionClass}>
          <div className="flex items-baseline justify-between gap-3">
            <h2 className="text-sm font-bold text-[#13221C]">Bobot kriteria</h2>
            <span className={`text-xs font-mono font-bold ${total === 100 ? 'text-[#1B6C47]' : 'text-[#8C1819]'}`}>
              Total {total}%{total === 100 ? '' : ' (harus 100%)'}
            </span>
          </div>
          <p className="text-xs text-[#385145]">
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
          <h2 className="text-sm font-bold text-[#13221C]">Lowongan program (multi-posisi)</h2>
          <label className="inline-flex items-center gap-2 text-xs font-semibold text-[#2D4439]">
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
                <p className="mt-1 text-[11px] text-[#385145]">Dipakai untuk memutus skor seri saat sistem menetapkan prioritas.</p>
              </div>
            </div>
          )}
        </section>
        </fieldset>

        <section className={sectionClass}>
          <h2 className="text-sm font-bold text-[#13221C]">Target Pendidikan (tier kampus)</h2>
          {d.is_program_vacancy ? (
            <p className="text-xs text-[#385145]">Lowongan program tidak memakai tier kampus.</p>
          ) : (
            <>
              <p className="text-xs text-[#385145]">
                Kosongkan ketiganya bila nama kampus tidak boleh berpengaruh pada skor. Kampus di luar daftar mendapat nilai dasar.
              </p>
              <CampusTagInput label="Tier 1" tags={d.tier_1} onChange={(tags) => update({ tier_1: tags })} />
              <CampusTagInput label="Tier 2" tags={d.tier_2} onChange={(tags) => update({ tier_2: tags })} />
              <CampusTagInput label="Tier 3" tags={d.tier_3} onChange={(tags) => update({ tier_3: tags })} />
            </>
          )}
        </section>

        {formError && (
          <p role="alert" className="p-3 rounded-lg bg-[#FDEEEE] border border-[#F2C4C4] text-xs text-[#8C1819]">
            {formError}
          </p>
        )}

        <div className="flex justify-end gap-2">
          <button type="button" onClick={() => setEditing(null)} className="px-4 py-2 rounded-lg bg-[#EBF1EE] text-[#2D4439] text-xs font-semibold">
            Batal
          </button>
          {(canEditAll || !d.is_program_vacancy) && (
            <button
              type="submit"
              disabled={saving || (canEditAll && total !== 100)}
              className="px-6 py-2.5 rounded-lg bg-[#1B4938] hover:bg-[#265B46] text-white text-xs font-bold disabled:opacity-50"
            >
              {saving ? 'Menyimpan…' : canEditAll ? 'Simpan lowongan' : 'Simpan tier kampus'}
            </button>
          )}
        </div>
      </form>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-[#D5DFD9] pb-3">
        <div>
          <h1 className="text-xl font-bold text-[#13221C]">{canEditAll ? 'Kelola Lowongan' : 'Lowongan'}</h1>
          <p className="text-xs text-[#385145]">
            {canEditAll
              ? 'Persyaratan, bobot kriteria, dan tier kampus per posisi.'
              : 'Atur tier kampus per posisi. Persyaratan lain dan bobot diatur admin.'}
          </p>
        </div>
        {canEditAll && (
        <button
          type="button"
          onClick={() => {
            setNotice(null);
            setFormError(null);
            setEditing({ draft: { ...EMPTY }, isNew: true });
          }}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-[#1B4938] hover:bg-[#265B46] text-white text-xs font-bold"
        >
          <Plus className="w-4 h-4" />
          <span>Tambah lowongan</span>
        </button>
        )}
      </div>

      {notice && (
        <div className="p-4 rounded-xl border border-[#BBE5CD] bg-[#EBF6EF] text-xs text-[#124B2E] space-y-2" role="status">
          <p>{notice.text}</p>
          {notice.warnings.length > 0 && (
            <ul className="space-y-1 text-[#7A3E02]">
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
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#1B4938] text-white font-semibold"
            >
              <RefreshCw className="w-3.5 h-3.5" />
              <span>Nilai ulang kandidat lowongan ini</span>
            </button>
          )}
        </div>
      )}

      {loadError && <p role="alert" className="text-xs text-[#8C1819]">{loadError}</p>}

      <div className="overflow-x-auto rounded-xl border border-[#D5DFD9] bg-[#FCFDFC]">
        <table className="w-full text-left text-sm">
          <thead className="bg-[#EBF1EE] text-xs font-semibold text-[#2D4439]">
            <tr>
              <th className="py-3 px-4">Posisi</th>
              <th className="py-3 px-4">Jenis</th>
              <th className="py-3 px-4" title="Keahlian / Pengalaman / Pendidikan / Preferensi">Bobot</th>
              <th className="py-3 px-4">Kandidat</th>
              <th className="py-3 px-4">Status</th>
              <th className="py-3 px-4 text-right">Aksi</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#E2E9E5]">
            {rows.map(({ vacancy: v, sort_order, application_count, stale_count }) => {
              const w = v.weights;
              return (
                <tr key={v.vacancy_id}>
                  <td className="py-3 px-4">
                    <p className="font-semibold text-[#13221C]">{v.position_title}</p>
                    <p className="text-[11px] font-mono text-[#385145]">{v.vacancy_id}</p>
                  </td>
                  <td className="py-3 px-4 text-xs text-[#2D4439]">
                    {v.is_program_vacancy ? `Program ${v.program_id}` : 'Reguler'}
                  </td>
                  <td className="py-3 px-4 text-xs font-mono text-[#2D4439]">
                    {w
                      ? [w.weight_skills, w.weight_experience, w.weight_education, w.weight_preference]
                          .map((x) => Math.round(x * 100))
                          .join(' / ')
                      : '40 / 35 / 15 / 10'}
                  </td>
                  <td className="py-3 px-4 text-xs text-[#2D4439]">
                    {application_count}
                    {stale_count > 0 && (
                      <span className="ml-2 px-1.5 py-0.5 rounded bg-[#FEF6E8] border border-[#F8D8A7] text-[#7A3E02]">
                        {stale_count} usang
                      </span>
                    )}
                  </td>
                  <td className="py-3 px-4 text-xs">
                    {v.is_open ?? true ? (
                      <span className="text-[#1B6C47] font-semibold">Dibuka</span>
                    ) : (
                      <span className="text-[#768F83] font-semibold">Ditutup</span>
                    )}
                  </td>
                  <td className="py-3 px-4">
                    <div className="flex justify-end gap-2">
                      {stale_count > 0 && (
                        <button
                          type="button"
                          onClick={() => reassessAll(v.vacancy_id)}
                          className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg border border-[#D5DFD9] text-xs font-semibold text-[#2D4439]"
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
                        aria-label={`${canEditAll ? 'Ubah' : v.is_program_vacancy ? 'Lihat' : 'Atur tier kampus'} ${v.position_title}`}
                        className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg border border-[#D5DFD9] text-xs font-semibold text-[#2D4439]"
                      >
                        <Pencil className="w-3.5 h-3.5" />
                        <span>{canEditAll ? 'Ubah' : v.is_program_vacancy ? 'Lihat' : 'Atur tier'}</span>
                      </button>
                    </div>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
};
