import React from 'react';
import { ArrowRight, FileText } from 'lucide-react';
import type { CandidateScoreDossier } from '../../types';
import { getVisualBandColor, getCampusTierMeta, getRecruitmentStageBadge, scoreColor } from '../../utils/formatters';
import { ScoreRing } from '../ui/motion';

interface LeaderboardTableProps {
  dossiers: CandidateScoreDossier[];
  onOpenDossier: (dossier: CandidateScoreDossier) => void;
  positionTitles?: Record<string, string>;
}

const th = 'py-3.5 px-4 sm:px-5 text-[13px] font-semibold text-slate-600 border-b border-slate-200 whitespace-nowrap';
const td = 'py-3.5 px-4 sm:px-5 border-b border-slate-100 align-middle';

export const LeaderboardTable: React.FC<LeaderboardTableProps> = ({ dossiers, onOpenDossier, positionTitles = {} }) => {
  if (dossiers.length === 0) {
    return (
      <div className="rv d5 card p-10 sm:p-12 text-center flex flex-col items-center gap-3">
        <span className="float-y w-14 h-14 rounded-2xl bg-slate-100 flex items-center justify-center text-slate-600">
          <FileText aria-hidden="true" className="w-7 h-7" />
        </span>
        <h2 className="m-0 font-display text-lg font-bold text-slate-900">Belum ada kandidat yang cocok dengan filter</h2>
        <p className="m-0 text-[15px] text-slate-600 max-w-md">
          Ubah filter lowongan, kategori, atau skor minimum. Kandidat baru muncul di sini setelah mengirim lamaran.
        </p>
      </div>
    );
  }

  return (
    <div className="rv d5 card !rounded-[18px] overflow-hidden">
      <div className="relative overflow-x-auto">
        <table className="w-full min-w-[820px] text-left border-collapse text-[15px]">
          <thead>
            <tr>
              <th scope="col" className={`${th} w-14 text-center`}>No.</th>
              <th scope="col" className={th}>Lamaran</th>
              <th scope="col" className={th}>Skor</th>
              <th scope="col" className={th}>Kategori</th>
              <th scope="col" className={th}>Tier Kampus</th>
              <th scope="col" className={th}>Status</th>
              <th scope="col" className={`${th} hidden xl:table-cell`}>Kelebihan</th>
              <th scope="col" className={th}>
                <span className="sr-only">Aksi</span>
              </th>
            </tr>
          </thead>
          <tbody>
            {dossiers.map((dossier, idx) => {
              const bandMeta = getVisualBandColor(dossier.visual_band);
              const tierMeta = getCampusTierMeta(dossier.resolved_campus_tier);
              const stageMeta = getRecruitmentStageBadge(dossier.evaluation_stage);
              const score = dossier.final_score;
              const running = score === null && dossier.assessment_status !== 'gagal';

              return (
                <tr
                  key={dossier.application_id}
                  onClick={() => onOpenDossier(dossier)}
                  className="group hover:bg-slate-50 transition-colors cursor-pointer"
                >
                  <td className={`${td} text-center text-sm text-slate-600 tabular-nums`}>{idx + 1}</td>

                  <td className={td}>
                    <span className="block font-semibold text-slate-900">
                      {positionTitles[dossier.vacancy_id] ?? dossier.vacancy_id}
                    </span>
                    <span className="block text-[13px] font-mono text-slate-600">{dossier.application_id}</span>
                  </td>

                  <td className={td}>
                    {score !== null ? (
                      <span className="inline-flex items-center gap-3">
                        <ScoreRing value={score} size={40} stroke={4} color={scoreColor(score)} />
                        <span className="font-display font-extrabold text-xl tabular-nums text-slate-900">{score}</span>
                        <span className="sr-only">dari 100</span>
                      </span>
                    ) : running ? (
                      <span className="inline-flex items-center gap-3">
                        <span aria-hidden="true" className="w-[22px] h-[22px] rounded-full border-[2.4px] border-accent border-r-transparent animate-spin" />
                        <span aria-hidden="true" className="skeleton inline-block w-16 h-3.5" />
                        <span className="sr-only">Belum dinilai</span>
                      </span>
                    ) : (
                      <span className="text-slate-600">—</span>
                    )}
                  </td>

                  <td className={td}>
                    <div className="flex flex-wrap items-center gap-1.5">
                      <span className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-[13px] font-semibold ${bandMeta.bg} ${bandMeta.text}`}>
                        <span aria-hidden="true" className={`w-1.5 h-1.5 rounded-full ${bandMeta.dot}`} />
                        <span>{dossier.visual_band}</span>
                      </span>
                      {dossier.assessment_status === 'gagal' && (
                        <span
                          title={dossier.assessment_error ?? 'Penilaian AI gagal'}
                          className="px-2 py-0.5 rounded-full text-xs font-semibold bg-red-50 text-red-700"
                        >
                          Penilaian gagal
                        </span>
                      )}
                      {dossier.assessment_status === 'menunggu' && (
                        <span className="px-2 py-0.5 rounded-full text-xs font-semibold bg-blue-50 text-blue-700">Sedang dinilai</span>
                      )}
                      {dossier.is_stale && (
                        <span
                          title="Persyaratan lowongan berubah setelah kandidat dinilai"
                          className="px-2 py-0.5 rounded-full text-xs font-semibold bg-amber-50 text-amber-800"
                        >
                          Perlu dinilai ulang
                        </span>
                      )}
                    </div>
                  </td>

                  <td className={td}>
                    <span
                      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-[13px] font-medium border whitespace-nowrap ${tierMeta.badgeClass}`}
                      title={tierMeta.desc}
                    >
                      {tierMeta.label}
                    </span>
                  </td>

                  <td className={td}>
                    <span className={`inline-flex px-2.5 py-0.5 rounded-full text-[13px] font-semibold border ${stageMeta.badgeClass}`}>
                      {dossier.evaluation_stage}
                    </span>
                  </td>

                  <td className={`${td} hidden xl:table-cell max-w-xs`}>
                    <div className="flex flex-wrap gap-1">
                      {dossier.kelebihan.slice(0, 2).map((item, sIdx) => (
                        <span
                          key={sIdx}
                          className="text-[13px] px-2 py-0.5 rounded-md bg-slate-100 text-slate-700 truncate max-w-[220px]"
                          title={item}
                        >
                          {item}
                        </span>
                      ))}
                    </div>
                  </td>

                  <td className={`${td} text-right`}>
                    <button
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation();
                        onOpenDossier(dossier);
                      }}
                      className="inline-flex items-center gap-1.5 min-h-[40px] px-3.5 rounded-[10px] text-sm font-semibold text-blue-700 bg-blue-50 hover:bg-blue-100 whitespace-nowrap transition-colors"
                    >
                      <span>Lihat Detail</span>
                      <ArrowRight aria-hidden="true" className="w-3.5 h-3.5 opacity-75 transition-transform group-hover:translate-x-[3px] group-hover:opacity-100" />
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
