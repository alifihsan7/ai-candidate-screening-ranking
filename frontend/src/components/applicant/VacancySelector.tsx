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
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-[#D5DFD9] pb-3">
        <div>
          <h2 className="text-lg font-bold text-[#13221C] flex items-center gap-2">
            <Briefcase className="w-5 h-5 text-[#1B4938]" />
            <span>Pilihan Lowongan Kerja Aktif</span>
          </h2>
          <p className="text-xs text-[#385145] mt-0.5">
            Simulasi portal rekrutmen. Pemilihan lowongan bukan bagian dari Rule Screening; di produksi
            kandidat datang lewat tautan lowongan (<code>?vacancy=ID</code>) dan langsung ke unggah CV.
          </p>
        </div>
        <span className="text-xs font-mono px-2.5 py-1 rounded bg-[#EBF1EE] border border-[#D5DFD9] text-[#2D4439] font-medium self-start sm:self-auto">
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
                  ? 'bg-[#EBF6EF] border-[#1B4938] ring-2 ring-[#1B4938]/20 shadow-tactile'
                  : 'bg-[#FCFDFC] border-[#D5DFD9] hover:border-[#1B4938]/60 hover:bg-[#F5F8F6] shadow-tactile-sm'
              }`}
            >
              <div>
                {/* Header Row: ID & Work Model Badge */}
                <div className="flex items-center justify-between gap-2 mb-2">
                  <span className="font-mono text-xs font-semibold px-2 py-0.5 rounded bg-[#EBF1EE] text-[#2D4439] border border-[#D5DFD9]">
                    {vac.vacancy_id}
                  </span>
                  <div className="flex items-center gap-1.5">
                    {vac.is_program_vacancy && (
                      <span className="inline-flex items-center gap-1 text-[10px] font-mono font-medium px-2 py-0.5 rounded bg-[#FEF6E8] text-[#7A3E02] border border-[#F8D8A7]">
                        <Layers className="w-2.5 h-2.5" />
                        Program Multi
                      </span>
                    )}
                    <span className="text-[10px] font-mono uppercase tracking-wider px-2 py-0.5 rounded bg-[#F5F8F6] text-[#385145] border border-[#E2E9E5]">
                      {vac.work_model}
                    </span>
                  </div>
                </div>

                {/* Job Title */}
                <h3 className="text-base font-bold text-[#13221C] group-hover:text-[#1B4938] transition-colors line-clamp-1 mb-2">
                  {vac.position_title}
                </h3>

                {/* Location & Salary Range */}
                <div className="space-y-1.5 text-xs mb-3 font-mono">
                  <div className="flex items-center gap-1.5 text-[#385145]">
                    <MapPin className="w-3.5 h-3.5 text-[#2D4439] flex-shrink-0" />
                    <span className="truncate">{vac.work_location}</span>
                  </div>
                  <div className="flex items-center gap-1.5 text-[#1B6C47] font-semibold">
                    <Banknote className="w-3.5 h-3.5 text-[#1B6C47] flex-shrink-0" />
                    <span>
                      {formatRupiah(vac.salary_bracket_min)} - {formatRupiah(vac.salary_bracket_max)}
                    </span>
                  </div>
                </div>

                {/* Requirements Pills */}
                <div className="grid grid-cols-2 gap-2 text-[11px] text-[#2D4439] bg-[#F5F8F6] p-2 rounded-lg border border-[#E2E9E5] mb-3 font-medium">
                  <div className="flex items-center gap-1.5">
                    <GraduationCap className="w-3.5 h-3.5 text-[#1B4938] flex-shrink-0" />
                    <span className="truncate">Min. {vac.required_education_level} (IPK {vac.minimum_gpa})</span>
                  </div>
                  <div className="flex items-center gap-1.5">
                    <Clock className="w-3.5 h-3.5 text-[#8A4C05] flex-shrink-0" />
                    <span className="truncate">{formatDurationMonths(vac.required_experience_months)}</span>
                  </div>
                </div>

                {/* Key Competencies Badges */}
                <div className="space-y-1">
                  <span className="text-[10px] uppercase tracking-wider font-semibold text-[#385145]">
                    Kompetensi Kunci:
                  </span>
                  <div className="flex flex-wrap gap-1">
                    {vac.key_competencies.slice(0, 4).map((comp) => (
                      <span
                        key={comp}
                        className="text-[10px] font-mono px-2 py-0.5 rounded bg-[#EBF1EE] text-[#2D4439] border border-[#D5DFD9]"
                      >
                        {comp}
                      </span>
                    ))}
                    {vac.key_competencies.length > 4 && (
                      <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-[#F5F8F6] text-[#385145] border border-[#E2E9E5]">
                        +{vac.key_competencies.length - 4}
                      </span>
                    )}
                  </div>
                </div>
              </div>

              {/* Selection Status indicator */}
              <div className="mt-4 pt-2.5 border-t border-[#E2E9E5] flex items-center justify-between">
                <span className="text-xs font-medium">
                  {isSelected ? (
                    <span className="text-[#1B4938] font-bold flex items-center gap-1.5">
                      <CheckCircle2 className="w-3.5 h-3.5 text-[#1B6C47]" /> Posisi Terpilih
                    </span>
                  ) : (
                    <span className="text-[#768F83] group-hover:text-[#13221C] transition-colors">
                      Klik untuk Memilih
                    </span>
                  )}
                </span>
                <span className="text-[10px] font-mono text-[#385145]">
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
