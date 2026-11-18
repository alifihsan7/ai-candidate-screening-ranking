import React from 'react';
import { Search, SlidersHorizontal } from 'lucide-react';
import type { JobPositionRequirement, CandidateScoreDossier } from '../../types';
import { CustomSelect } from '../ui/CustomSelect';
import { CountUp } from '../ui/motion';

interface HrLeaderboardFilterProps {
  vacancies: JobPositionRequirement[];
  selectedVacancyId: string;
  onSelectVacancy: (vacancyId: string) => void;
  selectedBand: string;
  onSelectBand: (band: string) => void;
  searchQuery: string;
  onSearchChange: (query: string) => void;
  minScore: number;
  onMinScoreChange: (score: number) => void;
  dossiers: CandidateScoreDossier[];
}

export const HrLeaderboardFilter: React.FC<HrLeaderboardFilterProps> = ({
  vacancies,
  selectedVacancyId,
  onSelectVacancy,
  selectedBand,
  onSelectBand,
  searchQuery,
  onSearchChange,
  minScore,
  onMinScoreChange,
  dossiers,
}) => {
  const total = dossiers.length;
  const countHigh = dossiers.filter((d) => d.visual_band === 'Tinggi').length;
  const countMed = dossiers.filter((d) => d.visual_band === 'Sedang').length;
  const countLow = dossiers.filter((d) => d.visual_band === 'Rendah').length;
  const countUnscored = dossiers.filter((d) => d.final_score === null).length;
  const countRunning = dossiers.filter((d) => d.final_score === null && d.assessment_status === 'menunggu').length;
  const countInterview = dossiers.filter((d) => d.evaluation_stage === 'Interview').length;
  const countSpk = dossiers.filter((d) => d.evaluation_stage === 'SPK').length;
  const scoredValues = dossiers.map((d) => d.final_score).filter((v): v is number => v !== null);
  const avgScore =
    scoredValues.length > 0 ? Math.round(scoredValues.reduce((acc, v) => acc + v, 0) / scoredValues.length) : 0;
  const pct = (n: number) => (total > 0 ? Math.round((n / total) * 100) : 0);

  const kpis = [
    { label: 'Jumlah kandidat', value: total, note: `${scoredValues.length} sudah dinilai`, dot: '#2563EB' },
    { label: 'Tinggi (≥80)', value: countHigh, note: `${pct(countHigh)}% dari semua kandidat`, dot: '#10B981' },
    { label: 'Tahap Interview', value: countInterview, note: `${countSpk} di tahap SPK`, dot: '#8B5CF6' },
    {
      label: 'Belum dinilai',
      value: countUnscored,
      note: countRunning > 0 ? `${countRunning} sedang dinilai AI` : 'Tidak ada penilaian berjalan',
      dot: '#94A3B8',
    },
  ];

  const segments = [
    { label: 'Tinggi', count: countHigh, color: '#10B981', delay: 0.3 },
    { label: 'Sedang', count: countMed, color: '#F59E0B', delay: 0.45 },
    { label: 'Rendah', count: countLow, color: '#EF4444', delay: 0.6 },
  ];
  const scoredTotal = countHigh + countMed + countLow;

  const vacancyOptions = [
    { value: 'ALL', label: 'Semua lowongan', badge: `${vacancies.length} lowongan` },
    ...vacancies.map((v) => ({
      value: v.vacancy_id,
      label: v.position_title,
      description: `${v.work_location} • Min. ${v.required_education_level}`,
    })),
  ];

  return (
    <div className="flex flex-col gap-6">
      <div className="grid gap-4 grid-cols-2 lg:grid-cols-4">
        {kpis.map((k, i) => (
          <div
            key={k.label}
            style={{ animationDelay: `${0.15 + i * 0.06}s` }}
            className="rv lift card !rounded-[18px] p-4 sm:p-[22px] flex flex-col gap-2.5 shadow-[0_16px_32px_-24px_rgba(15,23,42,.4)]"
          >
            <span className="flex items-center gap-2 text-sm font-medium text-slate-600">
              <span aria-hidden="true" className="w-2 h-2 rounded-full flex-shrink-0" style={{ background: k.dot }} />
              {k.label}
            </span>
            <CountUp value={k.value} className="font-display font-extrabold text-[30px] sm:text-[36px] leading-none tracking-[-0.02em] tabular-nums text-slate-900" />
            <span className="text-[13px] text-slate-600">{k.note}</span>
          </div>
        ))}
      </div>

      <section aria-label="Sebaran kategori skor" className="rv d4 card !rounded-[18px] p-5 sm:p-[22px] flex flex-col gap-3.5">
        <div className="flex flex-wrap justify-between gap-x-3 gap-y-1">
          <h2 className="m-0 font-display font-bold text-base text-slate-900">Sebaran kategori</h2>
          <span className="text-sm text-slate-600">
            Rata-rata skor {avgScore} dari {scoredValues.length} yang sudah dinilai
          </span>
        </div>
        <div aria-hidden="true" className="flex h-3.5 rounded-full overflow-hidden gap-[3px] bg-slate-100">
          {scoredTotal > 0 &&
            segments
              .filter((s) => s.count > 0)
              .map((s) => (
                <span
                  key={s.label}
                  className="grow-x h-full"
                  style={{ flex: s.count, background: s.color, animationDelay: `${s.delay}s` }}
                />
              ))}
        </div>
        <ul className="list-none m-0 p-0 flex flex-wrap gap-x-5 gap-y-2 text-sm text-slate-700">
          {segments.map((s) => (
            <li key={s.label} className="flex items-center gap-2">
              <span aria-hidden="true" className="w-2.5 h-2.5 rounded-[3px]" style={{ background: s.color }} />
              {s.label} <span className="font-semibold tabular-nums">{s.count}</span>
            </li>
          ))}
          <li className="flex items-center gap-2">
            <span aria-hidden="true" className="w-2.5 h-2.5 rounded-[3px] bg-slate-300" />
            Belum dinilai <span className="font-semibold tabular-nums">{countUnscored}</span>
          </li>
        </ul>
      </section>

      <div className="rv d5 flex flex-col gap-4">
        <div className="flex flex-wrap gap-3 items-end justify-between">
          <div role="group" aria-label="Saring kategori" className="flex flex-wrap gap-2">
            {[
              { id: 'Semua', label: 'Semua', count: total },
              { id: 'Tinggi', label: 'Tinggi (>=80)', count: countHigh },
              { id: 'Sedang', label: 'Sedang (50-79)', count: countMed },
              { id: 'Rendah', label: 'Rendah (<50)', count: countLow },
              { id: 'Belum Dinilai', label: 'Belum dinilai', count: countUnscored },
            ].map((band) => {
              const isActive = selectedBand === band.id;
              return (
                <button
                  key={band.id}
                  type="button"
                  aria-pressed={isActive}
                  onClick={() => onSelectBand(band.id)}
                  className="pill inline-flex items-center gap-2"
                >
                  <span>{band.label}</span>
                  <span
                    className={`text-[13px] tabular-nums px-1.5 rounded-full ${
                      isActive ? 'bg-white/20 text-white' : 'bg-slate-100 text-slate-700'
                    }`}
                  >
                    {band.count}
                  </span>
                </button>
              );
            })}
          </div>

          <div className="w-full sm:w-auto sm:flex-[0_1_340px]">
            <label htmlFor="hr-search" className="sr-only">
              Cari nomor lamaran atau keahlian
            </label>
            <div className="relative">
              <Search aria-hidden="true" className="absolute left-3.5 top-1/2 -translate-y-1/2 w-[18px] h-[18px] text-slate-500 pointer-events-none" />
              <input
                id="hr-search"
                type="search"
                value={searchQuery}
                onChange={(e) => onSearchChange(e.target.value)}
                placeholder="Misalnya APP-1A2B3C4D5E atau Python"
                className="field !pl-11 !rounded-xl"
              />
            </div>
          </div>
        </div>

        <div className="card !rounded-[18px] p-4 sm:px-5 grid gap-4 grid-cols-1 md:grid-cols-2 items-end">
          <CustomSelect label="Lowongan" options={vacancyOptions} value={selectedVacancyId} onChange={onSelectVacancy} />
          <div>
            <div className="flex items-center justify-between mb-1.5">
              <label htmlFor="hr-min-score" className="text-sm font-medium text-slate-700 flex items-center gap-1.5">
                <SlidersHorizontal aria-hidden="true" className="w-4 h-4 text-accent" />
                <span>Skor minimum</span>
              </label>
              <span className="text-sm font-bold text-accent tabular-nums">&ge; {minScore} / 100</span>
            </div>
            <input
              id="hr-min-score"
              type="range"
              min="0"
              max="100"
              value={minScore}
              onChange={(e) => onMinScoreChange(parseInt(e.target.value, 10))}
              className="w-full h-12 accent-accent cursor-pointer"
            />
          </div>
        </div>
      </div>
    </div>
  );
};
