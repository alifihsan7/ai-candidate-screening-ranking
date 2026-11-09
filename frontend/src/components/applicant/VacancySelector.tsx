import React from 'react';
import {
  Briefcase,
  MapPin,
  GraduationCap,
  Clock,
  Layers,
  CheckCircle2,
  Banknote,
} from 'lucide-react';
import type { JobPositionRequirement } from '../../types';
import { formatRupiah, formatDurationMonths } from '../../utils/formatters';

interface VacancySelectorProps {
  vacancies: JobPositionRequirement[];
  selectedVacancyId: string;
  onSelectVacancy: (vacancyId: string) => void;
}

export const VacancySelector: React.FC<VacancySelectorProps> = ({
  vacancies,
  selectedVacancyId,
  onSelectVacancy,
}) => {
  return (
    <div className="space-y-4">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-tig-border pb-3">
        <div>
          <h2 className="text-lg font-bold text-white flex items-center gap-2">
            <Briefcase className="w-5 h-5 text-sky-400" />
            <span>Pilihan Lowongan Kerja Aktif</span>
          </h2>
          <p className="text-xs text-slate-400 mt-0.5">
            Pilih formasi target. Setiap posisi memiliki rubrik 4-dimensi dan bobot spesifik sesuai standar TIG.
          </p>
        </div>
        <span className="text-xs font-mono px-2.5 py-1 rounded bg-slate-800 border border-slate-700 text-slate-300 self-start sm:self-auto">
          {vacancies.length} Formasi Terbuka
        </span>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3.5">
        {vacancies.map((vac) => {
          const isSelected = vac.vacancy_id === selectedVacancyId;

          return (
            <div
              key={vac.vacancy_id}
              onClick={() => onSelectVacancy(vac.vacancy_id)}
              className={`group relative p-4 rounded-xl border text-left cursor-pointer transition-all duration-150 flex flex-col justify-between ${
                isSelected
                  ? 'bg-sky-950/40 border-sky-500 ring-2 ring-sky-500/20 shadow-tactile'
                  : 'bg-tig-surfaceCard border-slate-800 hover:border-slate-700 hover:bg-tig-surfaceElevated shadow-sm'
              }`}
            >
              <div>
                {/* Header Row: ID & Work Model Badge */}
                <div className="flex items-center justify-between gap-2 mb-2">
                  <span className="font-mono text-xs font-semibold px-2 py-0.5 rounded bg-slate-800 text-slate-300 border border-slate-700">
                    {vac.vacancy_id}
                  </span>
                  <div className="flex items-center gap-1.5">
                    {vac.is_program_vacancy && (
                      <span className="inline-flex items-center gap-1 text-[10px] font-mono px-2 py-0.5 rounded bg-amber-500/10 text-amber-300 border border-amber-500/30">
                        <Layers className="w-2.5 h-2.5" />
                        Program Multi
                      </span>
                    )}
                    <span className="text-[10px] font-mono uppercase tracking-wider px-2 py-0.5 rounded bg-slate-900 text-slate-300 border border-slate-800">
                      {vac.work_model}
                    </span>
                  </div>
                </div>

                {/* Job Title */}
                <h3 className="text-base font-bold text-white group-hover:text-sky-300 transition-colors line-clamp-1 mb-2">
                  {vac.position_title}
                </h3>

                {/* Location & Salary Range */}
                <div className="space-y-1.5 text-xs text-slate-300 mb-3 font-mono">
                  <div className="flex items-center gap-1.5 text-slate-400">
                    <MapPin className="w-3.5 h-3.5 text-slate-500 flex-shrink-0" />
                    <span className="truncate">{vac.work_location}</span>
                  </div>
                  <div className="flex items-center gap-1.5 text-emerald-400">
                    <Banknote className="w-3.5 h-3.5 text-emerald-500 flex-shrink-0" />
                    <span>
                      {formatRupiah(vac.salary_bracket_min)} - {formatRupiah(vac.salary_bracket_max)}
                    </span>
                  </div>
                </div>

                {/* Requirements Pills */}
                <div className="grid grid-cols-2 gap-2 text-[11px] text-slate-400 bg-tig-surface/60 p-2 rounded-lg border border-slate-800/80 mb-3">
                  <div className="flex items-center gap-1.5">
                    <GraduationCap className="w-3.5 h-3.5 text-sky-400 flex-shrink-0" />
                    <span className="truncate">Min. {vac.required_education_level} (IPK {vac.minimum_gpa})</span>
                  </div>
                  <div className="flex items-center gap-1.5">
                    <Clock className="w-3.5 h-3.5 text-amber-400 flex-shrink-0" />
                    <span className="truncate">{formatDurationMonths(vac.required_experience_months)}</span>
                  </div>
                </div>

                {/* Key Competencies Badges */}
                <div className="space-y-1">
                  <span className="text-[10px] uppercase tracking-wider font-semibold text-slate-500">
                    Kompetensi Kunci:
                  </span>
                  <div className="flex flex-wrap gap-1">
                    {vac.key_competencies.slice(0, 4).map((comp) => (
                      <span
                        key={comp}
                        className="text-[10px] font-mono px-2 py-0.5 rounded bg-slate-800/70 text-slate-300 border border-slate-700/60"
                      >
                        {comp}
                      </span>
                    ))}
                    {vac.key_competencies.length > 4 && (
                      <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-slate-900 text-slate-500">
                        +{vac.key_competencies.length - 4}
                      </span>
                    )}
                  </div>
                </div>
              </div>

              {/* Selection Status indicator */}
              <div className="mt-4 pt-2.5 border-t border-slate-800/80 flex items-center justify-between">
                <span className="text-xs font-medium">
                  {isSelected ? (
                    <span className="text-sky-400 flex items-center gap-1.5">
                      <CheckCircle2 className="w-3.5 h-3.5" /> Posisi Terpilih
                    </span>
                  ) : (
                    <span className="text-slate-500 group-hover:text-slate-300 transition-colors">
                      Klik untuk Memilih
                    </span>
                  )}
                </span>
                <span className="text-[10px] font-mono text-slate-500">
                  Bobot Skills 40%
                </span>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};
