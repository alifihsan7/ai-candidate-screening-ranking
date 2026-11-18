import React from 'react';
import {
  FileText,
  ChevronRight,
} from 'lucide-react';
import type { CandidateScoreDossier } from '../../types';
import {
  getVisualBandColor,
  getCampusTierMeta,
} from '../../utils/formatters';

interface LeaderboardTableProps {
  dossiers: CandidateScoreDossier[];
  onOpenDossier: (dossier: CandidateScoreDossier) => void;
  positionTitles?: Record<string, string>;
}

export const LeaderboardTable: React.FC<LeaderboardTableProps> = ({
  dossiers,
  onOpenDossier,
  positionTitles = {},
}) => {
  if (dossiers.length === 0) {
    return (
      <div className="p-12 rounded-xl border border-dashed border-[#D5DFD9] bg-[#FCFDFC] text-center space-y-3 shadow-tactile-sm">
        <div className="w-12 h-12 mx-auto rounded-full bg-[#EBF1EE] flex items-center justify-center text-[#385145]">
          <FileText className="w-6 h-6 text-[#1B4938]" />
        </div>
        <h4 className="text-sm font-bold text-[#13221C]">Belum ada kandidat yang cocok dengan filter</h4>
        <p className="text-xs text-[#385145] max-w-sm mx-auto">
          Ubah filter lowongan, kategori, atau skor minimum. Kandidat baru muncul di sini setelah mengirim lamaran.
        </p>
      </div>
    );
  }

  return (
    <div className="rounded-xl border border-[#D5DFD9] bg-[#FCFDFC] shadow-tactile overflow-hidden">
      <div className="relative overflow-x-auto">
        <table className="w-full text-left border-collapse">
          <thead>
            <tr className="border-b border-[#D5DFD9] bg-[#EBF1EE] text-xs font-semibold text-[#2D4439]">
              <th className="py-3 px-4 w-14 text-center">No.</th>
              <th className="py-3 px-4">Lamaran</th>
              <th className="py-3 px-4">Kategori</th>
              <th className="py-3 px-4">Skor</th>
              <th className="py-3 px-4">Tier Kampus</th>
              <th className="py-3 px-4">Status</th>
              <th className="py-3 px-4 hidden lg:table-cell">Kelebihan</th>
              <th className="py-3 px-4 text-right">
                <span className="sr-only">Aksi</span>
              </th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#E2E9E5] text-sm">
            {dossiers.map((dossier, idx) => {
              const rank = idx + 1;
              const bandMeta = getVisualBandColor(dossier.visual_band);
              const tierMeta = getCampusTierMeta(dossier.resolved_campus_tier);

              const score = dossier.final_score;

              return (
                <tr
                  key={dossier.application_id}
                  onClick={() => onOpenDossier(dossier)}
                  className="group hover:bg-[#F5F8F6] transition-colors cursor-pointer"
                >
                  <td className="py-3.5 px-4 text-center font-mono text-xs text-[#385145] tabular-nums">
                    {rank}
                  </td>

                  <td className="py-3.5 px-4">
                    <div className="flex flex-col">
                      <span className="font-mono font-bold text-[#1B4938] text-xs">
                        {dossier.application_id}
                      </span>
                      <span className="text-[11px] text-[#385145]">
                        {positionTitles[dossier.vacancy_id] ?? dossier.vacancy_id}
                      </span>
                    </div>
                  </td>

                  <td className="py-3.5 px-4">
                    <span
                      className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold border ${bandMeta.bg} ${bandMeta.text} ${bandMeta.border}`}
                    >
                      <span className={`w-1.5 h-1.5 rounded-full ${bandMeta.dot}`} />
                      <span>{dossier.visual_band}</span>
                    </span>
                    {dossier.assessment_status === 'gagal' && (
                      <span
                        title={dossier.assessment_error ?? 'Penilaian AI gagal'}
                        className="ml-1.5 px-1.5 py-0.5 rounded text-[11px] font-semibold bg-[#FDEEEE] border border-[#F2C4C4] text-[#8C1819]"
                      >
                        Penilaian gagal
                      </span>
                    )}
                    {dossier.assessment_status === 'menunggu' && (
                      <span className="ml-1.5 px-1.5 py-0.5 rounded text-[11px] font-semibold bg-[#EBF1EE] border border-[#D5DFD9] text-[#385145]">
                        Sedang dinilai
                      </span>
                    )}
                    {dossier.is_stale && (
                      <span
                        title="Persyaratan lowongan berubah setelah kandidat dinilai"
                        className="ml-1.5 px-1.5 py-0.5 rounded text-[11px] font-semibold bg-[#FEF6E8] border border-[#F8D8A7] text-[#7A3E02]"
                      >
                        Perlu dinilai ulang
                      </span>
                    )}
                  </td>

                  <td className="py-3.5 px-4">
                    <div className="flex flex-col gap-1 w-28">
                      <div className="flex items-baseline justify-between font-mono">
                        <span className="text-base font-bold text-[#13221C] tabular-nums">
                          {score ?? '—'}
                        </span>
                        <span className="text-[11px] text-[#768F83]">/ 100</span>
                      </div>
                      <div className="w-full h-1.5 bg-[#EBF1EE] rounded-full overflow-hidden">
                        {score !== null && (
                          <div
                            className={`h-full rounded-full ${
                              score >= 80 ? 'bg-[#1B6C47]' : score >= 50 ? 'bg-[#8A4C05]' : 'bg-[#9E2A2B]'
                            }`}
                            style={{ width: `${score}%` }}
                          />
                        )}
                      </div>
                    </div>
                  </td>

                  <td className="py-3.5 px-4">
                    <span
                      className={`inline-flex items-center px-2 py-0.5 rounded text-[11px] font-medium border whitespace-nowrap ${tierMeta.badgeClass}`}
                      title={tierMeta.desc}
                    >
                      {tierMeta.label}
                    </span>
                  </td>

                  <td className="py-3.5 px-4 text-xs text-[#2D4439] font-medium">
                    {dossier.evaluation_stage}
                  </td>

                  <td className="py-3.5 px-4 hidden lg:table-cell max-w-xs">
                    <div className="flex flex-wrap gap-1">
                      {dossier.kelebihan.slice(0, 2).map((item, sIdx) => (
                        <span
                          key={sIdx}
                          className="text-[11px] px-2 py-0.5 rounded bg-[#EBF1EE] text-[#2D4439] border border-[#D5DFD9] truncate max-w-[220px]"
                          title={item}
                        >
                          {item}
                        </span>
                      ))}
                    </div>
                  </td>

                  <td className="py-3.5 px-4 text-right">
                    <button
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation();
                        onOpenDossier(dossier);
                      }}
                      className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#EBF1EE] group-hover:bg-[#1B4938] text-[#13221C] group-hover:text-white text-xs font-semibold border border-[#D5DFD9] group-hover:border-[#1B4938] transition-all duration-150 shadow-tactile-sm"
                    >
                      <span>Lihat Detail</span>
                      <ChevronRight className="w-3.5 h-3.5" />
                    </button>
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
