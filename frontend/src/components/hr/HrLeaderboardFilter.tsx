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
  const scoredValues = dossiers
    .map((d) => d.final_score)
    .filter((v): v is number => v !== null);
  const avgScore =
    scoredValues.length > 0
      ? Math.round(scoredValues.reduce((acc, v) => acc + v, 0) / scoredValues.length)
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
        <div className="p-3.5 rounded-xl border border-[#D5DFD9] bg-[#FCFDFC] shadow-tactile-sm">
          <span className="text-[11px] font-mono uppercase tracking-wider text-[#385145] block mb-1">
            Total Dossier
          </span>
          <div className="flex items-baseline gap-2">
            <span className="text-2xl font-bold font-mono text-[#13221C] tabular-nums">
              {total}
            </span>
            <span className="text-xs text-[#768F83]">kandidat</span>
          </div>
        </div>

        <div className="p-3.5 rounded-xl border border-[#BBE5CD] bg-[#EBF6EF] shadow-tactile-sm">
          <span className="text-[11px] font-mono uppercase tracking-wider text-[#124B2E] block mb-1 flex items-center gap-1 font-semibold">
            <span className="w-2 h-2 rounded-full bg-[#1B6C47]" />
            Band Tinggi (&ge;80)
          </span>
          <div className="flex items-baseline gap-2">
            <span className="text-2xl font-bold font-mono text-[#124B2E] tabular-nums">
              {countHigh}
            </span>
            <span className="text-xs text-[#1B6C47] font-mono font-medium">
              ({total > 0 ? Math.round((countHigh / total) * 100) : 0}%)
            </span>
          </div>
        </div>

        <div className="p-3.5 rounded-xl border border-[#F8D8A7] bg-[#FEF6E8] shadow-tactile-sm">
          <span className="text-[11px] font-mono uppercase tracking-wider text-[#7A3E02] block mb-1 flex items-center gap-1 font-semibold">
            <span className="w-2 h-2 rounded-full bg-[#8A4C05]" />
            Band Sedang (50-79)
          </span>
          <div className="flex items-baseline gap-2">
            <span className="text-2xl font-bold font-mono text-[#7A3E02] tabular-nums">
              {countMed}
            </span>
            <span className="text-xs text-[#8A4C05] font-mono font-medium">
              ({total > 0 ? Math.round((countMed / total) * 100) : 0}%)
            </span>
          </div>
        </div>

        <div className="p-3.5 rounded-xl border border-[#F6C1C1] bg-[#FCEBEB] shadow-tactile-sm">
          <span className="text-[11px] font-mono uppercase tracking-wider text-[#8C1819] block mb-1 flex items-center gap-1 font-semibold">
            <span className="w-2 h-2 rounded-full bg-[#9E2A2B]" />
            Band Rendah (&lt;50)
          </span>
          <div className="flex items-baseline gap-2">
            <span className="text-2xl font-bold font-mono text-[#8C1819] tabular-nums">
              {countLow}
            </span>
            <span className="text-xs text-[#9E2A2B] font-mono font-medium">
              ({total > 0 ? Math.round((countLow / total) * 100) : 0}%)
            </span>
          </div>
        </div>

        <div className="col-span-2 sm:col-span-1 p-3.5 rounded-xl border border-[#A5D6B6] bg-[#E6F4EA] shadow-tactile-sm">
          <span className="text-[11px] font-mono uppercase tracking-wider text-[#0E432B] block mb-1 flex items-center gap-1 font-semibold">
            <TrendingUp className="w-3.5 h-3.5 text-[#0E432B]" />
            Rata-Rata Skor
          </span>
          <div className="flex items-baseline gap-2">
            <span className="text-2xl font-bold font-mono text-[#0E432B] tabular-nums">
              {avgScore}
            </span>
            <span className="text-xs text-[#134E35] font-mono font-medium">/ 100</span>
          </div>
        </div>
      </div>

      {/* Main Filter Control Bar */}
      <div className="p-4 rounded-xl border border-[#D5DFD9] bg-[#FCFDFC] space-y-3.5 shadow-tactile-sm">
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
            <label className="block text-xs font-semibold uppercase tracking-wider text-[#13221C] mb-1.5">
              Cari Berdasarkan ID / Keahlian
            </label>
            <div className="relative">
              <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-[#768F83]">
                <Search className="w-4 h-4" />
              </div>
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => onSearchChange(e.target.value)}
                placeholder="ID (misal APP-BE-8891A) atau skill (Golang, Python)..."
                className="w-full pl-9 pr-3.5 py-2.5 rounded-lg bg-[#FCFDFC] border border-[#D5DFD9] text-sm text-[#13221C] placeholder-[#768F83] focus:border-[#1B4938] outline-none"
              />
            </div>
          </div>

          {/* Min Score Threshold Slider */}
          <div>
            <div className="flex items-center justify-between mb-1.5">
              <label className="text-xs font-semibold uppercase tracking-wider text-[#13221C] flex items-center gap-1.5">
                <SlidersHorizontal className="w-3.5 h-3.5 text-[#1B4938]" />
                <span>Ambang Skor Minimum:</span>
              </label>
              <span className="text-xs font-mono font-bold text-[#1B4938]">
                &ge; {minScore} / 100
              </span>
            </div>
            <input
              type="range"
              min="0"
              max="100"
              value={minScore}
              onChange={(e) => onMinScoreChange(parseInt(e.target.value, 10))}
              className="w-full accent-[#1B4938] h-2 bg-[#EBF1EE] rounded-lg cursor-pointer"
            />
          </div>
        </div>

        {/* Visual Band Segmented Control Tabs */}
        <div className="pt-2 border-t border-[#E2E9E5] flex flex-col sm:flex-row sm:items-center justify-between gap-2.5">
          <div className="flex items-center gap-1.5 text-xs text-[#385145]">
            <Filter className="w-3.5 h-3.5 text-[#2D4439]" />
            <span>Visual Score Band:</span>
          </div>

          <div className="flex flex-wrap items-center gap-1.5">
            {[
              { id: 'Semua', label: 'Semua Band', count: total },
              { id: 'Tinggi', label: 'Tinggi (>=80)', count: countHigh, color: 'text-[#124B2E]' },
              { id: 'Sedang', label: 'Sedang (50-79)', count: countMed, color: 'text-[#7A3E02]' },
              { id: 'Rendah', label: 'Rendah (<50)', count: countLow, color: 'text-[#8C1819]' },
            ].map((band) => {
              const isActive = selectedBand === band.id;
              return (
                <button
                  key={band.id}
                  type="button"
                  onClick={() => onSelectBand(band.id)}
                  className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition-all duration-150 flex items-center gap-2 ${
                    isActive
                      ? 'bg-[#1B4938] text-white shadow-tactile'
                      : 'text-[#2D4439] hover:text-[#13221C] hover:bg-[#EBF1EE]'
                  }`}
                >
                  <span className={isActive ? 'text-white' : band.color || ''}>{band.label}</span>
                  <span
                    className={`text-[10px] font-mono px-1.5 py-0.2 rounded ${
                      isActive ? 'bg-[#265B46] text-white' : 'bg-[#EBF1EE] text-[#385145]'
                    }`}
                  >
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
