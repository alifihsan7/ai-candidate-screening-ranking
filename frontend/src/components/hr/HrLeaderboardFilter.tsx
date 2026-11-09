import React from 'react';
import {
  Filter,
  Search,
  SlidersHorizontal,
  TrendingUp,
} from 'lucide-react';
import type { JobPositionRequirement, CandidateScoreDossier } from '../../types';
import { CustomSelect } from '../ui/CustomSelect';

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
  // Compute Telemetry Stats
  const total = dossiers.length;
  const countHigh = dossiers.filter((d) => d.visual_band === 'Tinggi').length;
  const countMed = dossiers.filter((d) => d.visual_band === 'Sedang').length;
  const countLow = dossiers.filter((d) => d.visual_band === 'Rendah').length;
  const avgScore =
    total > 0
      ? Math.round(dossiers.reduce((acc, d) => acc + d.final_score, 0) / total)
      : 0;

  const vacancyOptions = [
    { value: 'ALL', label: 'Semua Lowongan Aktif', badge: `${vacancies.length} Formasi` },
    ...vacancies.map((v) => ({
      value: v.vacancy_id,
      label: v.position_title,
      badge: v.vacancy_id,
      description: `${v.work_location} • Min. ${v.required_education_level}`,
    })),
  ];

  return (
    <div className="space-y-4">
      {/* Top Telemetry Metric Cards */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3">
        <div className="p-3.5 rounded-xl border border-slate-800 bg-tig-surfaceCard">
          <span className="text-[11px] font-mono uppercase tracking-wider text-slate-400 block mb-1">
            Total Dossier
          </span>
          <div className="flex items-baseline gap-2">
            <span className="text-2xl font-bold font-mono text-white tabular-nums">
              {total}
            </span>
            <span className="text-xs text-slate-500">kandidat</span>
          </div>
        </div>

        <div className="p-3.5 rounded-xl border border-emerald-800/40 bg-emerald-950/20">
          <span className="text-[11px] font-mono uppercase tracking-wider text-emerald-400 block mb-1 flex items-center gap-1">
            <span className="w-2 h-2 rounded-full bg-emerald-400" />
            Band Tinggi (&ge;80)
          </span>
          <div className="flex items-baseline gap-2">
            <span className="text-2xl font-bold font-mono text-emerald-300 tabular-nums">
              {countHigh}
            </span>
            <span className="text-xs text-emerald-500 font-mono">
              ({total > 0 ? Math.round((countHigh / total) * 100) : 0}%)
            </span>
          </div>
        </div>

        <div className="p-3.5 rounded-xl border border-amber-800/40 bg-amber-950/20">
          <span className="text-[11px] font-mono uppercase tracking-wider text-amber-400 block mb-1 flex items-center gap-1">
            <span className="w-2 h-2 rounded-full bg-amber-400" />
            Band Sedang (50-79)
          </span>
          <div className="flex items-baseline gap-2">
            <span className="text-2xl font-bold font-mono text-amber-300 tabular-nums">
              {countMed}
            </span>
            <span className="text-xs text-amber-500 font-mono">
              ({total > 0 ? Math.round((countMed / total) * 100) : 0}%)
            </span>
          </div>
        </div>

        <div className="p-3.5 rounded-xl border border-slate-800 bg-slate-900/40">
          <span className="text-[11px] font-mono uppercase tracking-wider text-slate-400 block mb-1 flex items-center gap-1">
            <span className="w-2 h-2 rounded-full bg-slate-500" />
            Band Rendah (&lt;50)
          </span>
          <div className="flex items-baseline gap-2">
            <span className="text-2xl font-bold font-mono text-slate-300 tabular-nums">
              {countLow}
            </span>
            <span className="text-xs text-slate-500 font-mono">
              ({total > 0 ? Math.round((countLow / total) * 100) : 0}%)
            </span>
          </div>
        </div>

        <div className="col-span-2 sm:col-span-1 p-3.5 rounded-xl border border-sky-800/40 bg-sky-950/20">
          <span className="text-[11px] font-mono uppercase tracking-wider text-sky-400 block mb-1 flex items-center gap-1">
            <TrendingUp className="w-3.5 h-3.5" />
            Rata-Rata Skor
          </span>
          <div className="flex items-baseline gap-2">
            <span className="text-2xl font-bold font-mono text-sky-300 tabular-nums">
              {avgScore}
            </span>
            <span className="text-xs text-sky-500 font-mono">/ 100</span>
          </div>
        </div>
      </div>

      {/* Main Filter Control Bar */}
      <div className="p-4 rounded-xl border border-slate-800 bg-tig-surfaceCard space-y-3.5">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3 items-center">
          {/* Vacancy Selector */}
          <div>
            <CustomSelect
              label="Filter Formasi Lowongan"
              options={vacancyOptions}
              value={selectedVacancyId}
              onChange={onSelectVacancy}
            />
          </div>

          {/* Search Query */}
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-1.5">
              Cari Berdasarkan ID / Keahlian
            </label>
            <div className="relative">
              <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-slate-500">
                <Search className="w-4 h-4" />
              </div>
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => onSearchChange(e.target.value)}
                placeholder="ID (misal APP-BE-8891A) atau skill (Golang, Python)..."
                className="w-full pl-9 pr-3.5 py-2.5 rounded-lg bg-tig-surfaceElevated border border-slate-700 text-sm text-slate-100 placeholder-slate-500 focus:border-sky-500 outline-none"
              />
            </div>
          </div>

          {/* Min Score Threshold Slider */}
          <div>
            <div className="flex items-center justify-between mb-1.5">
              <label className="text-xs font-semibold uppercase tracking-wider text-slate-300 flex items-center gap-1.5">
                <SlidersHorizontal className="w-3.5 h-3.5 text-sky-400" />
                <span>Ambang Skor Minimum:</span>
              </label>
              <span className="text-xs font-mono font-bold text-sky-400">
                &ge; {minScore} / 100
              </span>
            </div>
            <input
              type="range"
              min="0"
              max="100"
              value={minScore}
              onChange={(e) => onMinScoreChange(parseInt(e.target.value, 10))}
              className="w-full accent-sky-500 h-2 bg-slate-800 rounded-lg cursor-pointer"
            />
          </div>
        </div>

        {/* Visual Band Segmented Control Tabs */}
        <div className="pt-2 border-t border-slate-800/80 flex flex-col sm:flex-row sm:items-center justify-between gap-2.5">
          <div className="flex items-center gap-1.5 text-xs text-slate-400">
            <Filter className="w-3.5 h-3.5 text-slate-500" />
            <span>Visual Score Band:</span>
          </div>

          <div className="flex flex-wrap items-center gap-1.5">
            {[
              { id: 'Semua', label: 'Semua Band', count: total },
              { id: 'Tinggi', label: 'Tinggi (>=80)', count: countHigh, color: 'text-emerald-400' },
              { id: 'Sedang', label: 'Sedang (50-79)', count: countMed, color: 'text-amber-400' },
              { id: 'Rendah', label: 'Rendah (<50)', count: countLow, color: 'text-slate-400' },
            ].map((band) => {
              const isActive = selectedBand === band.id;
              return (
                <button
                  key={band.id}
                  type="button"
                  onClick={() => onSelectBand(band.id)}
                  className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-all duration-150 flex items-center gap-2 ${
                    isActive
                      ? 'bg-slate-700 text-white shadow-tactile font-semibold border border-slate-600'
                      : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/60 border border-transparent'
                  }`}
                >
                  <span className={band.color || ''}>{band.label}</span>
                  <span className="text-[10px] font-mono px-1.5 py-0.2 rounded bg-slate-900/80 text-slate-400">
                    {band.count}
                  </span>
                </button>
              );
            })}
          </div>
        </div>
      </div>
    </div>
  );
};
