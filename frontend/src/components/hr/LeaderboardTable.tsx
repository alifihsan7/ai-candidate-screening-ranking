import React from 'react';
import {
  FileText,
  ChevronRight,
} from 'lucide-react';
import type { CandidateScoreDossier } from '../../types';
import {
  getVisualBandColor,
  getCampusTierMeta,
  formatDurationMonths,
} from '../../utils/formatters';

interface LeaderboardTableProps {
  dossiers: CandidateScoreDossier[];
  onOpenDossier: (dossier: CandidateScoreDossier) => void;
}

export const LeaderboardTable: React.FC<LeaderboardTableProps> = ({
  dossiers,
  onOpenDossier,
}) => {
  if (dossiers.length === 0) {
    return (
      <div className="p-12 rounded-xl border border-dashed border-slate-800 bg-tig-surfaceCard text-center space-y-3">
        <div className="w-12 h-12 mx-auto rounded-full bg-slate-800 flex items-center justify-center text-slate-500">
          <FileText className="w-6 h-6" />
        </div>
        <h4 className="text-sm font-semibold text-slate-200">
          Tidak Ada Dossier Kandidat yang Sesuai Filter
        </h4>
        <p className="text-xs text-slate-400 max-w-sm mx-auto">
          Coba sesuaikan ambang batas skor, filter formasi, atau masukkan berkas pelamar baru melalui Portal Pelamar.
        </p>
      </div>
    );
  }

  return (
    <div className="rounded-xl border border-tig-border bg-tig-surfaceCard shadow-tactile overflow-hidden">
      <div className="overflow-x-auto">
        <table className="w-full text-left border-collapse">
          <thead>
            <tr className="border-b border-tig-border bg-tig-surfaceElevated text-[11px] font-mono uppercase tracking-wider text-slate-400">
              <th className="py-3 px-4 w-14 text-center">Rank</th>
              <th className="py-3 px-4">ID Pelamar (Anonim)</th>
              <th className="py-3 px-4">Visual Band</th>
              <th className="py-3 px-4">Skor Akhir (0-100)</th>
              <th className="py-3 px-4">Tier Kampus</th>
              <th className="py-3 px-4">Pengalaman</th>
              <th className="py-3 px-4 hidden lg:table-cell">Keunggulan Utama</th>
              <th className="py-3 px-4 text-right">Aksi</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/80 text-sm">
            {dossiers.map((dossier, idx) => {
              const rank = idx + 1;
              const bandMeta = getVisualBandColor(dossier.visual_band);
              const tierMeta = getCampusTierMeta(dossier.resolved_campus_tier);

              // Top experience duration from sub_scores or mock
              const expMonthsApprox = Math.round((dossier.sub_scores.score_experience / 100) * 36);

              return (
                <tr
                  key={dossier.application_id}
                  onClick={() => onOpenDossier(dossier)}
                  className="group hover:bg-slate-800/50 transition-colors cursor-pointer"
                >
                  {/* Rank Column */}
                  <td className="py-3.5 px-4 text-center">
                    <span
                      className={`inline-flex items-center justify-center w-7 h-7 rounded-lg font-mono text-xs font-bold ${
                        rank === 1
                          ? 'bg-amber-500/20 text-amber-300 border border-amber-500/40'
                          : rank === 2
                          ? 'bg-slate-300/20 text-slate-200 border border-slate-300/40'
                          : rank === 3
                          ? 'bg-amber-700/20 text-amber-500 border border-amber-700/40'
                          : 'text-slate-400 font-medium'
                      }`}
                    >
                      #{rank}
                    </span>
                  </td>

                  {/* Anonymous ID */}
                  <td className="py-3.5 px-4">
                    <div className="flex flex-col">
                      <span className="font-mono font-bold text-sky-400 text-xs">
                        {dossier.application_id}
                      </span>
                      <span className="text-[11px] text-slate-400">
                        {dossier.vacancy_id}
                      </span>
                    </div>
                  </td>

                  {/* Visual Band Badge */}
                  <td className="py-3.5 px-4">
                    <span
                      className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium border ${bandMeta.bg} ${bandMeta.text} ${bandMeta.border}`}
                    >
                      <span className={`w-1.5 h-1.5 rounded-full ${bandMeta.dot}`} />
                      <span>{dossier.visual_band}</span>
                    </span>
                  </td>

                  {/* Final Aggregate Score */}
                  <td className="py-3.5 px-4">
                    <div className="flex flex-col gap-1 w-28">
                      <div className="flex items-baseline justify-between font-mono">
                        <span className="text-base font-bold text-white tabular-nums">
                          {dossier.final_score}
                        </span>
                        <span className="text-[10px] text-slate-400">/ 100</span>
                      </div>
                      <div className="w-full h-1.5 bg-slate-800 rounded-full overflow-hidden">
                        <div
                          className={`h-full rounded-full ${
                            dossier.final_score >= 80
                              ? 'bg-emerald-400'
                              : dossier.final_score >= 50
                              ? 'bg-amber-400'
                              : 'bg-slate-500'
                          }`}
                          style={{ width: `${dossier.final_score}%` }}
                        />
                      </div>
                    </div>
                  </td>

                  {/* Campus Tier */}
                  <td className="py-3.5 px-4">
                    <span
                      className={`inline-flex items-center px-2 py-0.5 rounded text-[11px] font-mono border ${tierMeta.badgeClass}`}
                      title={tierMeta.desc}
                    >
                      {tierMeta.label}
                    </span>
                  </td>

                  {/* Total Experience */}
                  <td className="py-3.5 px-4 font-mono text-xs text-slate-300">
                    {formatDurationMonths(expMonthsApprox)}
                  </td>

                  {/* Main Strengths Badges */}
                  <td className="py-3.5 px-4 hidden lg:table-cell max-w-xs">
                    <div className="flex flex-wrap gap-1">
                      {dossier.kelebihan.slice(0, 2).map((item, sIdx) => (
                        <span
                          key={sIdx}
                          className="text-[10px] font-mono px-2 py-0.5 rounded bg-slate-800/80 text-slate-300 border border-slate-700/60 truncate max-w-[200px]"
                          title={item}
                        >
                          {item}
                        </span>
                      ))}
                    </div>
                  </td>

                  {/* Action Button */}
                  <td className="py-3.5 px-4 text-right">
                    <button
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation();
                        onOpenDossier(dossier);
                      }}
                      className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-800 group-hover:bg-sky-600 text-slate-200 group-hover:text-white text-xs font-semibold border border-slate-700 group-hover:border-sky-500 transition-all duration-150 shadow-sm"
                    >
                      <span>Dossier</span>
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
