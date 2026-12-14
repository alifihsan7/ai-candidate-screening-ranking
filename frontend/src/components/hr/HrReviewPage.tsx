import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { CheckCircle2, ClipboardCheck, ExternalLink, FileText, Scale } from 'lucide-react';
import { ApiError, cvDownloadUrl, fetchCalibration, fetchReviewQueue, saveHrReview } from '../../services/api';
import type {
  CalibrationReport,
  HrCategory,
  HrReview,
  HrReviewInput,
  JobPositionRequirement,
  ReviewQueueItem,
} from '../../types';
import { CustomSelect } from '../ui/CustomSelect';
import { prefersReducedMotion } from '../../utils/motion';
import { ApplicationFormDialog } from './ApplicationFormDialog';

export type ReviewTab = 'nilai' | 'banding';

interface HrReviewPageProps {
  tab: ReviewTab;
  vacancies: JobPositionRequirement[];
  onUnauthorized: () => void;
}

// Skala sama dengan rubrik Jev (src/screening/rubric.py)
const LEVELS: { value: number; label: string }[] = [
  { value: 0, label: 'Tidak sesuai' },
  { value: 25, label: 'Sedikit sesuai' },
  { value: 50, label: 'Sebagian sesuai' },
  { value: 75, label: 'Sebagian besar sesuai' },
  { value: 100, label: 'Sesuai penuh atau melebihi' },
];

const DIMENSIONS: { key: keyof Pick<HrReviewInput, 'level_skills' | 'level_experience' | 'level_education' | 'level_preference'>; label: string }[] = [
  { key: 'level_skills', label: 'Keahlian & Kompetensi' },
  { key: 'level_experience', label: 'Pengalaman Kerja' },
  { key: 'level_education', label: 'Pendidikan & IPK' },
  { key: 'level_preference', label: 'Preferensi & Kondisi Kerja' },
];

const CATEGORIES: HrCategory[] = ['Tinggi', 'Sedang', 'Rendah'];

const CATEGORY_STYLE: Record<HrCategory, string> = {
  Tinggi: 'bg-emerald-50 text-emerald-800 border-emerald-200',
  Sedang: 'bg-amber-50 text-amber-800 border-amber-200',
  Rendah: 'bg-red-50 text-red-800 border-red-200',
};

const emptyInput = (): HrReviewInput => ({
  score: NaN,
  category: '' as HrCategory,
  interview: null as unknown as boolean,
  level_skills: null,
  level_experience: null,
  level_education: null,
  level_preference: null,
  note: null,
});

const fromReview = (r: HrReview | null): HrReviewInput =>
  r
    ? {
        score: r.score,
        category: r.category,
        interview: r.interview,
        level_skills: r.level_skills,
        level_experience: r.level_experience,
        level_education: r.level_education,
        level_preference: r.level_preference,
        note: r.note,
      }
    : emptyInput();

const fmt = (n: number | null | undefined, digits = 1) => (n === null || n === undefined ? '–' : n.toFixed(digits));
const signed = (n: number | null | undefined) => (n === null || n === undefined ? '–' : `${n > 0 ? '+' : ''}${n.toFixed(1)}`);

const CategoryBadge: React.FC<{ value: HrCategory }> = ({ value }) => (
  <span className={`inline-flex px-2.5 py-0.5 rounded-full border text-[13px] font-semibold ${CATEGORY_STYLE[value]}`}>{value}</span>
);

/** Syarat lowongan ringkas, supaya HR menilai terhadap lowongan yang sama dengan sistem. */
const VacancyBrief: React.FC<{ vacancy?: JobPositionRequirement }> = ({ vacancy }) => {
  if (!vacancy) return null;
  const quals = vacancy.key_qualifications ?? [];
  return (
    <details className="rounded-2xl bg-slate-50 border border-slate-200 px-4 py-3 text-[15px] text-slate-700">
      <summary className="cursor-pointer font-semibold text-slate-900 min-h-[32px] flex items-center">
        Syarat lowongan {vacancy.position_title}
      </summary>
      <dl className="m-0 mt-3 grid gap-x-4 gap-y-2 sm:grid-cols-[max-content_1fr]">
        <dt className="text-slate-500">Pendidikan</dt>
        <dd className="m-0">
          {vacancy.required_education_level}, IPK minimal {vacancy.minimum_gpa.toFixed(2)}
          {vacancy.recommended_majors.length > 0 && ` (${vacancy.recommended_majors.join(', ')})`}
        </dd>
        <dt className="text-slate-500">Pengalaman</dt>
        <dd className="m-0">{vacancy.required_experience_months} bulan</dd>
        <dt className="text-slate-500">Kompetensi</dt>
        <dd className="m-0">{vacancy.key_competencies.join(', ') || '–'}</dd>
        {quals.length > 0 && (
          <>
            <dt className="text-slate-500">Kualifikasi</dt>
            <dd className="m-0">{quals.join(', ')}</dd>
          </>
        )}
      </dl>
    </details>
  );
};

const ReviewEditor: React.FC<{
  item: ReviewQueueItem;
  vacancy?: JobPositionRequirement;
  onSaved: (review: HrReview) => void;
  onUnauthorized: () => void;
}> = ({ item, vacancy, onSaved, onUnauthorized }) => {
  const [form, setForm] = useState<HrReviewInput>(() => fromReview(item.my_review));
  const [errors, setErrors] = useState<string[]>([]);
  const [saving, setSaving] = useState(false);
  const [savedAt, setSavedAt] = useState<string | null>(null);
  const [showForm, setShowForm] = useState(false);

  const formRef = useRef<HTMLFormElement>(null);

  // Pindah ke lamaran lain: tampilkan bagian atas formulir bila sudah tergulir lewat
  useEffect(() => {
    const top = formRef.current?.getBoundingClientRect().top ?? 0;
    if (top < 0) formRef.current?.scrollIntoView({ behavior: prefersReducedMotion() ? 'auto' : 'smooth', block: 'start' });
  }, []);

  const update = (patch: Partial<HrReviewInput>) => {
    setForm((f) => ({ ...f, ...patch }));
    setSavedAt(null);
    setErrors([]);
  };

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    const problems: string[] = [];
    if (!Number.isFinite(form.score) || form.score < 0 || form.score > 100) problems.push('Skor akhir harus 0 sampai 100.');
    if (!CATEGORIES.includes(form.category)) problems.push('Pilih kategori.');
    if (typeof form.interview !== 'boolean') problems.push('Pilih apakah kandidat lanjut wawancara.');
    setErrors(problems);
    if (problems.length) return;
    setSaving(true);
    try {
      const saved = await saveHrReview(item.application_id, { ...form, score: Math.round(form.score), note: form.note?.trim() || null });
      setSavedAt(saved.updated_at);
      onSaved(saved);
    } catch (err: unknown) {
      if (err instanceof ApiError && err.status === 401) return onUnauthorized();
      setErrors([err instanceof Error ? err.message : 'Penilaian gagal disimpan.']);
    } finally {
      setSaving(false);
    }
  };

  const id = (name: string) => `hr-${name}-${item.application_id}`;

  return (
    <form ref={formRef} onSubmit={submit} noValidate className="card card-raised p-5 sm:p-6 flex flex-col gap-5 scroll-mt-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="m-0 text-sm text-slate-500">{item.position_title}</p>
          <h2 className="m-0 font-mono text-lg font-bold text-slate-900 break-all">{item.application_id}</h2>
        </div>
        <div className="flex flex-wrap gap-2">
          {item.has_cv ? (
            <a href={cvDownloadUrl('recruiter', item.application_id, true)} target="_blank" rel="noopener noreferrer" className="btn btn-secondary btn-sm">
              <ExternalLink aria-hidden="true" className="w-4 h-4" />
              <span>Lihat CV</span>
            </a>
          ) : (
            <span className="text-sm text-slate-500 self-center">CV tidak tersimpan</span>
          )}
          <button type="button" onClick={() => setShowForm(true)} className="btn btn-secondary btn-sm">
            <FileText aria-hidden="true" className="w-4 h-4" />
            <span>Lihat Formulir</span>
          </button>
        </div>
      </div>

      <VacancyBrief vacancy={vacancy} />

      <fieldset className="m-0 p-0 border-0 flex flex-col gap-3">
        <legend className="field-label">Level per dimensi (opsional)</legend>
        <div className="grid gap-3 sm:grid-cols-2">
          {DIMENSIONS.map((d) => (
            <div key={d.key}>
              <label htmlFor={id(d.key)} className="block text-sm text-slate-600 mb-1">
                {d.label}
              </label>
              <select
                id={id(d.key)}
                className="field"
                value={form[d.key] ?? ''}
                onChange={(e) => update({ [d.key]: e.target.value === '' ? null : Number(e.target.value) } as Partial<HrReviewInput>)}
              >
                <option value="">Tidak diisi</option>
                {LEVELS.map((l) => (
                  <option key={l.value} value={l.value}>
                    {l.value} · {l.label}
                  </option>
                ))}
              </select>
            </div>
          ))}
        </div>
      </fieldset>

      <div className="grid gap-4 sm:grid-cols-[160px_1fr]">
        <div>
          <label htmlFor={id('score')} className="field-label">
            Skor akhir (0–100)
          </label>
          <input
            id={id('score')}
            type="number"
            min={0}
            max={100}
            inputMode="numeric"
            className="field tabular-nums"
            value={Number.isFinite(form.score) ? form.score : ''}
            onChange={(e) => update({ score: e.target.value === '' ? NaN : Number(e.target.value) })}
          />
        </div>
        <fieldset className="m-0 p-0 border-0">
          <legend className="field-label">Kategori</legend>
          <div className="flex flex-wrap gap-2">
            {CATEGORIES.map((c) => (
              <label
                key={c}
                className={`cursor-pointer min-h-[44px] px-4 inline-flex items-center gap-2 rounded-xl border text-[15px] ${
                  form.category === c ? CATEGORY_STYLE[c] + ' font-semibold' : 'bg-white border-slate-300 text-slate-700'
                }`}
              >
                <input type="radio" name={id('category')} className="accent-accent" checked={form.category === c} onChange={() => update({ category: c })} />
                <span>{c}</span>
              </label>
            ))}
          </div>
        </fieldset>
      </div>

      <fieldset className="m-0 p-0 border-0">
        <legend className="field-label">Lanjut ke wawancara?</legend>
        <div className="flex flex-wrap gap-2">
          {[
            { v: true, label: 'Ya' },
            { v: false, label: 'Tidak' },
          ].map((o) => (
            <label
              key={o.label}
              className={`cursor-pointer min-h-[44px] px-4 inline-flex items-center gap-2 rounded-xl border text-[15px] ${
                form.interview === o.v ? 'bg-blue-50 border-blue-300 text-blue-900 font-semibold' : 'bg-white border-slate-300 text-slate-700'
              }`}
            >
              <input type="radio" name={id('interview')} className="accent-accent" checked={form.interview === o.v} onChange={() => update({ interview: o.v })} />
              <span>{o.label}</span>
            </label>
          ))}
        </div>
      </fieldset>

      <div>
        <label htmlFor={id('note')} className="field-label">
          Catatan (opsional)
        </label>
        <textarea
          id={id('note')}
          rows={3}
          maxLength={2000}
          className="field resize-y"
          placeholder="Alasan singkat, misalnya kompetensi yang kurang"
          value={form.note ?? ''}
          onChange={(e) => update({ note: e.target.value })}
        />
      </div>

      {errors.length > 0 && (
        <ul role="alert" className="m-0 pl-5 text-sm text-red-700">
          {errors.map((e) => (
            <li key={e}>{e}</li>
          ))}
        </ul>
      )}

      <div className="flex flex-wrap items-center gap-3">
        <button type="submit" disabled={saving} className="btn btn-primary">
          {saving ? 'Menyimpan...' : item.my_review ? 'Simpan Perubahan' : 'Simpan Penilaian'}
        </button>
        {savedAt && (
          <span role="status" className="inline-flex items-center gap-1.5 text-[15px] text-emerald-700">
            <CheckCircle2 aria-hidden="true" className="w-4 h-4" />
            Tersimpan
          </span>
        )}
      </div>

      {showForm && <ApplicationFormDialog applicationId={item.application_id} onClose={() => setShowForm(false)} />}
    </form>
  );
};

const ReviewQueue: React.FC<{ vacancyId: string; vacancies: JobPositionRequirement[]; onUnauthorized: () => void }> = ({
  vacancyId,
  vacancies,
  onUnauthorized,
}) => {
  const [items, setItems] = useState<ReviewQueueItem[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [selected, setSelected] = useState<string | null>(null);

  useEffect(() => {
    let alive = true;
    fetchReviewQueue(vacancyId)
      .then((list) => {
        if (!alive) return;
        setItems(list);
        setSelected((list.find((i) => !i.my_review) ?? list[0])?.application_id ?? null);
      })
      .catch((err: unknown) => {
        if (!alive) return;
        if (err instanceof ApiError && err.status === 401) return onUnauthorized();
        setError(err instanceof Error ? err.message : 'Daftar penilaian gagal dimuat.');
      });
    return () => {
      alive = false;
    };
  }, [vacancyId, onUnauthorized]);

  const onSaved = useCallback((review: HrReview) => {
    setItems((list) => {
      if (!list) return list;
      const next = list.map((i) =>
        i.application_id === review.application_id
          ? { ...i, my_review: review, review_count: i.my_review ? i.review_count : i.review_count + 1 }
          : i
      );
      // Lanjut ke lamaran berikutnya yang belum dinilai
      const idx = next.findIndex((i) => i.application_id === review.application_id);
      const after = [...next.slice(idx + 1), ...next.slice(0, idx)].find((i) => !i.my_review);
      if (after) setTimeout(() => setSelected(after.application_id), 600);
      return next;
    });
  }, []);

  if (error) return <div role="alert" className="card p-6 text-red-800">{error}</div>;
  if (!items)
    return (
      <div role="status" aria-busy="true" className="card p-6 flex flex-col gap-3">
        <span className="sr-only">Memuat daftar penilaian...</span>
        {[0, 1, 2].map((i) => (
          <span key={i} className="skeleton h-5" style={{ width: `${80 - i * 15}%` }} />
        ))}
      </div>
    );
  if (items.length === 0)
    return <div className="card p-8 text-center text-[15px] text-slate-600">Belum ada lamaran untuk lowongan ini.</div>;

  const done = items.filter((i) => i.my_review).length;
  const current = items.find((i) => i.application_id === selected) ?? null;

  return (
    <div className="grid gap-5 lg:grid-cols-[minmax(0,2fr)_minmax(0,3fr)] items-start">
      <div className="card overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200 flex items-center justify-between gap-3">
          <span className="font-semibold text-slate-900">Lamaran</span>
          <span className="text-sm text-slate-600 tabular-nums">
            {done}/{items.length} sudah Anda nilai
          </span>
        </div>
        <ul className="m-0 p-0 list-none max-h-[70vh] overflow-y-auto">
          {items.map((i, idx) => {
            const active = i.application_id === selected;
            return (
              <li key={i.application_id} className="border-b border-slate-100 last:border-0">
                <button
                  type="button"
                  onClick={() => setSelected(i.application_id)}
                  aria-current={active ? 'true' : undefined}
                  className={`w-full text-left px-5 py-3 min-h-[56px] flex items-center gap-3 ${active ? 'bg-blue-50' : 'hover:bg-slate-50'}`}
                >
                  <span className="w-7 text-sm text-slate-500 tabular-nums">{idx + 1}.</span>
                  <span className="flex-1 min-w-0">
                    <span className="block font-mono text-sm text-slate-900 truncate">{i.application_id}</span>
                    <span className="block text-[13px] text-slate-500 truncate">{i.position_title}</span>
                  </span>
                  {i.my_review ? (
                    <span className="flex items-center gap-2 text-sm tabular-nums">
                      <span className="font-semibold text-slate-900">{i.my_review.score}</span>
                      <CategoryBadge value={i.my_review.category} />
                    </span>
                  ) : (
                    <span className="text-[13px] text-slate-500">Belum</span>
                  )}
                </button>
              </li>
            );
          })}
        </ul>
      </div>
      {current && (
        <ReviewEditor
          key={current.application_id}
          item={current}
          vacancy={vacancies.find((v) => v.vacancy_id === current.vacancy_id)}
          onSaved={onSaved}
          onUnauthorized={onUnauthorized}
        />
      )}
    </div>
  );
};

const Stat: React.FC<{ label: string; value: React.ReactNode; note?: React.ReactNode }> = ({ label, value, note }) => (
  <div className="card p-5 flex flex-col gap-1">
    <span className="text-sm text-slate-600">{label}</span>
    <span className="font-display text-2xl font-bold text-slate-900 tabular-nums">{value}</span>
    {note && <span className="text-[13px] text-slate-500">{note}</span>}
  </div>
);

const CalibrationView: React.FC<{ vacancyId: string; onUnauthorized: () => void }> = ({ vacancyId, onUnauthorized }) => {
  const [report, setReport] = useState<CalibrationReport | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let alive = true;
    fetchCalibration(vacancyId)
      .then((r) => alive && setReport(r))
      .catch((err: unknown) => {
        if (!alive) return;
        if (err instanceof ApiError && err.status === 401) return onUnauthorized();
        setError(err instanceof Error ? err.message : 'Perbandingan skor gagal dimuat.');
      });
    return () => {
      alive = false;
    };
  }, [vacancyId, onUnauthorized]);

  if (error) return <div role="alert" className="card p-6 text-red-800">{error}</div>;
  if (!report)
    return (
      <div role="status" aria-busy="true" className="card p-6">
        <span className="sr-only">Memuat perbandingan...</span>
        <span className="skeleton h-5 block w-2/3" />
      </div>
    );

  const s = report.summary;
  const n = s.pairs;
  const extra = [
    report.not_reviewed > 0 && `${report.not_reviewed} lamaran belum dinilai HR`,
    report.not_scored > 0 && `${report.not_scored} lamaran belum punya skor sistem`,
  ].filter(Boolean);

  return (
    <div className="flex flex-col gap-5">
      <p className="m-0 card p-4 text-[15px] text-slate-700">
        Perbandingan ini hanya bahan keputusan. Batas kategori, rubrik, dan skor yang tersimpan tidak berubah.
        {extra.length > 0 && <span className="block mt-1 text-slate-500">{extra.join('; ')}.</span>}
      </p>

      {n === 0 ? (
        <div className="card p-8 text-center text-[15px] text-slate-600">
          Belum ada lamaran yang punya skor sistem dan penilaian HR sekaligus.
        </div>
      ) : (
        <>
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <Stat label="Lamaran dibandingkan" value={n} note={n < 3 ? 'Butuh paling sedikit 3 untuk angka lain' : undefined} />
            <Stat
              label="Korelasi urutan (Spearman)"
              value={fmt(s.spearman, 2)}
              note="1 = urutan sistem sama dengan HR"
            />
            <Stat
              label="Kategori cocok"
              value={`${s.kategori_cocok}/${n}`}
              note={`Batas sekarang: Tinggi ≥ ${s.batas_tinggi}, Sedang ≥ ${s.batas_sedang}`}
            />
            <Stat label="Kandidat Tinggi" value={`${s.tinggi_sistem} vs ${s.tinggi_hr}`} note="Sistem vs HR" />
            <Stat
              label="Selisih rata-rata"
              value={signed(s.selisih_rata)}
              note={`Negatif = sistem lebih rendah dari HR. Rata-rata selisih absolut ${fmt(s.selisih_absolut_rata)}`}
            />
            <Stat
              label="Batas yang paling cocok dengan HR"
              value={s.batas_saran ? `${s.batas_saran.tinggi} / ${s.batas_saran.sedang}` : '–'}
              note={s.batas_saran ? `Tinggi / Sedang, ${s.batas_saran.cocok}/${n} kategori cocok` : undefined}
            />
            <Stat
              label="Pemetaan skor sistem ke skala HR"
              value={
                s.pemetaan_linear
                  ? `HR ≈ ${s.pemetaan_linear.a.toFixed(2)} × sistem ${s.pemetaan_linear.b >= 0 ? '+' : '−'} ${Math.abs(s.pemetaan_linear.b).toFixed(1)}`
                  : '–'
              }
              note={
                s.pemetaan_linear?.setara_hr_tinggi != null
                  ? `HR 80 setara sistem ${fmt(s.pemetaan_linear.setara_hr_tinggi)}; HR 50 setara ${fmt(s.pemetaan_linear.setara_hr_sedang)}`
                  : undefined
              }
            />
            <Stat
              label="Urutan kandidat wawancara"
              value={s.peluang_wawancara === null ? '–' : `${Math.round(s.peluang_wawancara * 100)}%`}
              note="Peluang sistem memberi skor lebih tinggi ke kandidat 'Ya wawancara' daripada 'Tidak'"
            />
          </div>

          <div className="card overflow-hidden">
            <div className="relative overflow-x-auto">
              <table className="w-full min-w-[720px] text-left border-collapse text-[15px]">
                <thead>
                  <tr className="text-[13px] text-slate-600">
                    <th scope="col" className="py-3 px-4 border-b border-slate-200">Lamaran</th>
                    <th scope="col" className="py-3 px-4 border-b border-slate-200 text-right">Sistem</th>
                    <th scope="col" className="py-3 px-4 border-b border-slate-200 text-right">HR</th>
                    <th scope="col" className="py-3 px-4 border-b border-slate-200 text-right">Selisih</th>
                    <th scope="col" className="py-3 px-4 border-b border-slate-200">Kategori sistem</th>
                    <th scope="col" className="py-3 px-4 border-b border-slate-200">Kategori HR</th>
                    <th scope="col" className="py-3 px-4 border-b border-slate-200">Wawancara</th>
                  </tr>
                </thead>
                <tbody>
                  {report.rows.map((r) => (
                    <tr key={r.application_id} className={r.system_category !== r.hr_category ? 'bg-amber-50/50' : ''}>
                      <td className="py-3 px-4 border-b border-slate-100 font-mono text-sm">
                        {r.application_id}
                        {r.review_count > 1 && <span className="ml-2 font-sans text-[13px] text-slate-500">{r.review_count} penilai</span>}
                      </td>
                      <td className="py-3 px-4 border-b border-slate-100 text-right tabular-nums">{r.system_score}</td>
                      <td className="py-3 px-4 border-b border-slate-100 text-right tabular-nums">{fmt(r.hr_score)}</td>
                      <td className="py-3 px-4 border-b border-slate-100 text-right tabular-nums">{signed(r.difference)}</td>
                      <td className="py-3 px-4 border-b border-slate-100">
                        <CategoryBadge value={r.system_category} />
                      </td>
                      <td className="py-3 px-4 border-b border-slate-100">
                        <CategoryBadge value={r.hr_category} />
                      </td>
                      <td className="py-3 px-4 border-b border-slate-100">{r.interview === null ? 'Seri' : r.interview ? 'Ya' : 'Tidak'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}
    </div>
  );
};

/**
 * Penilaian manual HR untuk kalibrasi skor. Tab "Nilai Kandidat" tidak menampilkan skor sistem
 * dan mengurutkan lamaran menurut ID, supaya HR menilai tanpa terpengaruh hasil AI.
 */
export const HrReviewPage: React.FC<HrReviewPageProps> = ({ tab, vacancies, onUnauthorized }) => {
  const [vacancyId, setVacancyId] = useState<string>(() =>
    vacancies.some((v) => v.vacancy_id === 'VAC-BE-01') ? 'VAC-BE-01' : vacancies[0]?.vacancy_id ?? 'ALL'
  );
  const options = useMemo(
    () => [{ value: 'ALL', label: 'Semua lowongan' }, ...vacancies.map((v) => ({ value: v.vacancy_id, label: v.position_title, badge: v.vacancy_id }))],
    [vacancies]
  );

  return (
    <div className="flex flex-col gap-5">
      <div className="card card-raised p-5 flex flex-wrap items-end justify-between gap-4">
        <div className="w-full sm:w-80">
          <CustomSelect id="hr-review-vacancy" label="Lowongan" options={options} value={vacancyId} onChange={setVacancyId} />
        </div>
        <p className="m-0 flex items-start gap-2 text-sm text-slate-600 max-w-xl">
          {tab === 'nilai' ? (
            <>
              <ClipboardCheck aria-hidden="true" className="w-4 h-4 mt-0.5 flex-shrink-0" />
              Skor sistem sengaja tidak ditampilkan di sini. Nilai dari CV dan formulir terhadap syarat lowongan.
            </>
          ) : (
            <>
              <Scale aria-hidden="true" className="w-4 h-4 mt-0.5 flex-shrink-0" />
              Skor HR dari beberapa penilai dirata-rata; kategori dan keputusan wawancara memakai suara terbanyak.
            </>
          )}
        </p>
      </div>
      {tab === 'nilai' ? (
        <ReviewQueue key={vacancyId} vacancyId={vacancyId} vacancies={vacancies} onUnauthorized={onUnauthorized} />
      ) : (
        <CalibrationView key={vacancyId} vacancyId={vacancyId} onUnauthorized={onUnauthorized} />
      )}
    </div>
  );
};
