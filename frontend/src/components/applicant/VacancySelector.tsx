import React from 'react';
import { Check, MapPin } from 'lucide-react';
import type { JobPositionRequirement } from '../../types';
import { formatRupiah, formatDurationMonths } from '../../utils/formatters';

const WORK_MODEL_LABEL: Record<string, string> = { WFO: 'Kerja di kantor', HYBRID: 'Hybrid', REMOTE: 'Remote' };

interface VacancySelectorProps {
  vacancies: JobPositionRequirement[];
  selectedVacancyId: string;
  onSelectVacancy: (vacancyId: string) => void;
  onViewDetail: (vacancyId: string) => void;
}

export const VacancySelector: React.FC<VacancySelectorProps> = ({
  vacancies,
  selectedVacancyId,
  onSelectVacancy,
  onViewDetail,
}) => {
  return (
    <div className="grid gap-5 grid-cols-[repeat(auto-fill,minmax(min(100%,320px),1fr))]">
      {vacancies.map((vac, i) => {
        const isSelected = vac.vacancy_id === selectedVacancyId;
        const shownSkills = vac.key_competencies.slice(0, 3);
        const moreSkills = vac.key_competencies.length - shownSkills.length;

        return (
          <div
            key={vac.vacancy_id}
            onClick={() => onSelectVacancy(vac.vacancy_id)}
            style={{ animationDelay: `${0.2 + Math.min(i, 8) * 0.06}s` }}
            className={`rv lift group cursor-pointer bg-white rounded-[20px] p-6 sm:p-[26px] flex flex-col gap-[18px] text-left ${
              isSelected
                ? 'border-2 border-accent shadow-[0_20px_40px_-22px_rgba(37,99,235,.55)]'
                : 'border border-slate-200 m-px'
            }`}
          >
            <div className={`flex justify-between gap-3 items-start ${isSelected ? 'select-ring rounded-xl' : ''}`}>
              <div className="flex flex-col gap-1.5 min-w-0">
                <h3 className="m-0 font-display font-bold text-xl tracking-[-0.01em] text-slate-900 break-words">
                  {vac.position_title}
                </h3>
                <span className="flex items-center gap-1.5 text-sm text-slate-600">
                  <MapPin aria-hidden="true" className="w-4 h-4 flex-shrink-0" />
                  {vac.work_location}
                </span>
              </div>
              <span
                aria-hidden="true"
                className={`flex-shrink-0 w-[26px] h-[26px] rounded-full flex items-center justify-center transition-all duration-200 ${
                  isSelected ? 'bg-accent text-white scale-100' : 'bg-slate-100 text-transparent scale-[.85]'
                }`}
              >
                <Check className="w-3.5 h-3.5" strokeWidth={3} />
              </span>
            </div>

            <div className="flex flex-wrap gap-2">
              <span className="px-2.5 py-1 rounded-lg bg-blue-50 text-blue-700 text-[13px] font-semibold">
                {WORK_MODEL_LABEL[vac.work_model] ?? vac.work_model}
              </span>
              <span className="px-2.5 py-1 rounded-lg bg-slate-100 text-slate-700 text-[13px] font-medium">
                {formatDurationMonths(vac.required_experience_months)}
              </span>
              <span className="px-2.5 py-1 rounded-lg bg-slate-100 text-slate-700 text-[13px] font-medium">
                Min. {vac.required_education_level} (IPK {vac.minimum_gpa})
              </span>
              {vac.is_program_vacancy && (
                <span className="px-2.5 py-1 rounded-lg bg-amber-50 text-amber-800 text-[13px] font-semibold">Program</span>
              )}
            </div>

            <div className="mt-auto flex flex-wrap justify-between items-center gap-x-3 gap-y-1 pt-4 border-t border-slate-100">
              <span className="text-[15px] font-semibold text-slate-900">
                {formatRupiah(vac.salary_bracket_min)} - {formatRupiah(vac.salary_bracket_max)}
              </span>
              <span className="text-[13px] text-slate-600">
                <span className="sr-only">Kompetensi yang dicari: </span>
                {shownSkills.join(' · ')}
                {moreSkills > 0 && ` · +${moreSkills}`}
              </span>
            </div>
            <div className="flex flex-wrap gap-2.5">
              <a
                href={`/lamar/lowongan/${encodeURIComponent(vac.vacancy_id)}`}
                onClick={(e) => {
                  e.preventDefault();
                  e.stopPropagation();
                  onViewDetail(vac.vacancy_id);
                }}
                className="btn btn-secondary"
              >
                Lihat detail
              </a>
              <button
                type="button"
                aria-pressed={isSelected}
                onClick={(e) => {
                  e.stopPropagation();
                  onSelectVacancy(vac.vacancy_id);
                }}
                className={`btn ${isSelected ? 'btn-primary' : 'btn-secondary'}`}
              >
                {isSelected ? 'Dipilih' : 'Pilih posisi ini'}
              </button>
            </div>
          </div>
        );
      })}
    </div>
  );
};
