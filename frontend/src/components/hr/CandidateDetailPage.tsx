import React, { useState, useEffect } from 'react';
import { AlertTriangle, ArrowLeft, Check, CheckCircle2, Download, ExternalLink, FileText, RefreshCw } from 'lucide-react';
import type { CandidateScoreDossier, RecruitmentStage, StageHistoryEntry, StoredCvInfo } from '../../types';
import { getCampusTierMeta, getRecruitmentStageBadge } from '../../utils/formatters';
import { CustomSelect } from '../ui/CustomSelect';
import { FillBar, ScoreRing } from '../ui/motion';
import { PageBand } from '../layout/PageBand';
import { ApplicationFormDialog } from './ApplicationFormDialog';
import { AssessmentTracePanel } from './AssessmentTracePanel';
import { cvDownloadUrl, fetchCvInfo, fetchStageHistory, reassessCandidate, updateCandidateStage } from '../../services/api';

interface CandidateDetailPageProps {
  dossier: CandidateScoreDossier;
  header: React.ReactNode;
  onBack: () => void;
  onUpdated: (dossier: CandidateScoreDossier) => void;
  positionTitle?: string;
}

const STAGE_OPTIONS: { value: RecruitmentStage; label: string }[] = [
  { value: 'Seleksi', label: 'Seleksi' },
  { value: 'Asesmen', label: 'Asesmen' },
  { value: 'Interview', label: 'Interview' },
  { value: 'SPK', label: 'SPK' },
  { value: 'Ditolak', label: 'Ditolak' },
];
const PIPELINE: RecruitmentStage[] = ['Seleksi', 'Asesmen', 'Interview', 'SPK'];

const DIMENSIONS = [
  { key: 'score_skills', label: '1. Keahlian & Kompetensi' },
  { key: 'score_experience', label: '2. Pengalaman Kerja' },
  { key: 'score_education', label: '3. Pendidikan & IPK' },
  { key: 'score_preference', label: '4. Preferensi & Kondisi Kerja' },
] as const;

// Warna di pita gelap: versi terang dari hijau/kuning/merah kategori
const BAND_ON_DARK: Record<string, { ring: string; chip: string }> = {
  Tinggi: { ring: '#34D399', chip: 'bg-emerald-400/20 text-emerald-200 border-emerald-300/30' },
  Sedang: { ring: '#FBBF24', chip: 'bg-amber-400/20 text-amber-100 border-amber-300/30' },
  Rendah: { ring: '#F87171', chip: 'bg-red-400/20 text-red-100 border-red-300/30' },
};
const NEUTRAL_CHIP = 'bg-white/[.08] text-slate-200 border-white/[.16]';

const card = 'card lift-soft p-5 sm:p-7 flex flex-col gap-5';
const cardTitle = 'm-0 font-display text-xl font-bold text-slate-900';

export const CandidateDetailPage: React.FC<CandidateDetailPageProps> = ({
  dossier,
  header,
  onBack,
  onUpdated,
  positionTitle,
}) => {
  const [hrBusy, setHrBusy] = useState(false);
  const [hrError, setHrError] = useState<string | null>(null);
  const [nextStage, setNextStage] = useState<RecruitmentStage>(dossier.evaluation_stage);
  const [stageNote, setStageNote] = useState('');
  const [history, setHistory] = useState<StageHistoryEntry[]>([]);
  const isProgram = (dossier.program_options?.length ?? 0) > 0;
  const primaryTitle = dossier.program_options?.find((o) => o.vacancy_id === dossier.vacancy_id)?.position_title;

  useEffect(() => {
    let cancelled = false;
    fetchStageHistory(dossier.application_id)
      .then((h) => {
        if (!cancelled) setHistory(h);
      })
      .catch(() => undefined);
    return () => {
      cancelled = true;
    };
  }, [dossier.application_id, dossier.evaluation_stage]);

  const runHrAction = async (action: () => Promise<CandidateScoreDossier>) => {
    setHrBusy(true);
    setHrError(null);
    try {
      onUpdated(await action());
    } catch (err: unknown) {
      setHrError(err instanceof Error ? err.message : 'Aksi gagal.');
    } finally {
      setHrBusy(false);
    }
  };

  const saveStage = async () => {
    await runHrAction(() => updateCandidateStage(dossier.application_id, nextStage, stageNote));
    setStageNote('');
  };

  const [formOpen, setFormOpen] = useState(false);
  // Info CV disimpan bersama id lamarannya, supaya saat pindah kandidat yang tampil "Memuat…", bukan CV kandidat sebelumnya.
  const [cvLoaded, setCvLoaded] = useState<{ id: string; info: StoredCvInfo | null } | null>(null);
  const cvInfo = cvLoaded?.id === dossier.application_id ? cvLoaded.info : undefined;

  useEffect(() => {
    let cancelled = false;
    const id = dossier.application_id;
    fetchCvInfo(id)
      .then((info) => {
        if (!cancelled) setCvLoaded({ id, info });
      })
      .catch(() => {
        if (!cancelled) setCvLoaded({ id, info: null });
      });
    return () => {
      cancelled = true;
    };
  }, [dossier.application_id]);

  const tierMeta = getCampusTierMeta(dossier.resolved_campus_tier);
  const stageMeta = getRecruitmentStageBadge(dossier.evaluation_stage);
  const onDark = BAND_ON_DARK[dossier.visual_band];

  const isScored = dossier.final_score !== null;
  const engineLabel =
    dossier.scoring_engine === 'jev' ? 'Dinilai AI (Jev)' : 'Dinilai dengan pencocokan teks lama, bukan AI';

  const rejected = dossier.evaluation_stage === 'Ditolak';
  const currentIdx = PIPELINE.indexOf(dossier.evaluation_stage);

  return (
    <>
      <PageBand tone="recruiter" glow="score" header={header} width="wide" bottomSpace="pt-2 pb-12">
        <div className="flex flex-col gap-7">
          <button
            type="button"
            onClick={onBack}
            className="rv d1 self-start inline-flex items-center gap-2 min-h-[44px] -my-2 text-[15px] text-blue-200 hover:text-white"
          >
            <ArrowLeft aria-hidden="true" className="w-4 h-4" />
            <span>Kembali ke Daftar Kandidat</span>
          </button>

          <div className="flex flex-wrap gap-8 items-center justify-between">
            <div className="flex flex-col gap-3 flex-[1_1_420px] min-w-0">
              <h1 id="candidate-detail-title" className="rv d2 m-0 font-display font-extrabold tracking-[-0.02em] leading-[1.1]">
                <span className="block text-base sm:text-lg font-semibold text-slate-400 tracking-normal mb-1">Detail Kandidat:</span>
                <span className="block text-[30px] sm:text-[40px] break-words">{positionTitle ?? dossier.vacancy_id}</span>
              </h1>
              <p className="rv d3 m-0 text-[15px] text-slate-300">
                <span className="font-mono">{dossier.application_id}</span> · {engineLabel}
              </p>
              <div className="rv d3 flex flex-wrap gap-2">
                <span className={`px-3 py-1.5 rounded-full text-[13px] font-semibold border ${onDark?.chip ?? NEUTRAL_CHIP}`}>
                  Kategori {dossier.visual_band}
                </span>
                <span className={`px-3 py-1.5 rounded-full text-[13px] font-semibold border ${NEUTRAL_CHIP}`} title={tierMeta.desc}>
                  Tier kampus: {tierMeta.label}
                </span>
                <span className={`px-3 py-1.5 rounded-full text-[13px] font-semibold border ${NEUTRAL_CHIP}`}>
                  Status: {stageMeta.label}
                </span>
              </div>
            </div>

            <div className="rv d2">
              {isScored ? (
                <ScoreRing
                  value={dossier.final_score!}
                  size={156}
                  stroke={12}
                  color={onDark?.ring ?? '#60A5FA'}
                  track="rgba(255,255,255,.12)"
                  label={`Skor ${dossier.final_score} dari 100`}
                >
                  <span className="font-display font-extrabold text-[46px] leading-none tabular-nums">{dossier.final_score}</span>
                  <span className="text-[13px] text-slate-400">dari 100</span>
                </ScoreRing>
              ) : (
                <ScoreRing value={0} size={156} stroke={12} color="#60A5FA" track="rgba(255,255,255,.12)" label="Belum dinilai">
                  <span className="skeleton !bg-none !bg-white/10 w-16 h-6" />
                  <span className="mt-2 text-[13px] text-slate-400">Belum dinilai</span>
                </ScoreRing>
              )}
            </div>
          </div>

          <ol aria-label="Tahap seleksi" className="rv d4 list-none m-0 p-0 grid grid-cols-4 gap-2">
            {PIPELINE.map((stage, i) => {
              const done = !rejected && i < currentIdx;
              const now = !rejected && i === currentIdx;
              return (
                <li key={stage} aria-current={now ? 'step' : undefined} className="flex flex-col gap-2.5 min-w-0">
                  <span aria-hidden="true" className="h-1 rounded bg-white/15 overflow-hidden">
                    {(done || now) && <span className={`block h-full bg-blue-400 ${now ? 'grow-x' : ''}`} style={{ animationDelay: '.6s' }} />}
                  </span>
                  <span
                    className={`flex items-center gap-2 text-sm ${
                      now ? 'font-bold text-white' : done ? 'text-blue-200' : 'text-slate-400'
                    }`}
                  >
                    {done && <Check aria-hidden="true" className="w-4 h-4 flex-shrink-0" strokeWidth={2.6} />}
                    {now && <span aria-hidden="true" className="pulse-dot w-2.5 h-2.5 rounded-full bg-blue-400 flex-shrink-0" />}
                    <span className="truncate">{stage}</span>
                  </span>
                </li>
              );
            })}
          </ol>
          {rejected && (
            <p className="m-0 -mt-3 text-sm text-red-200">Kandidat ini berstatus Ditolak.</p>
          )}
        </div>
      </PageBand>

      <main id="konten" className="max-w-[1280px] w-full mx-auto px-4 sm:px-6 pt-7 pb-16 flex flex-wrap gap-6 items-start flex-1">
        <div className="flex-[999_1_560px] min-w-0 flex flex-col gap-6">
          {dossier.is_stale && (
            <p className="rv m-0 p-4 rounded-2xl border border-amber-200 bg-amber-50 text-[15px] text-amber-900">
              Persyaratan atau bobot lowongan sudah diubah setelah kandidat ini dinilai. Klik &ldquo;Minta penilaian
              ulang&rdquo; supaya skornya memakai persyaratan terbaru.
            </p>
          )}

          {!isScored && dossier.assessment_status === 'gagal' ? (
            <p role="alert" className="rv m-0 p-4 rounded-2xl border border-red-200 bg-red-50 text-[15px] text-red-800">
              Penilaian AI gagal ({dossier.assessment_attempts ?? 0} kali percobaan)
              {dossier.assessment_error ? `: ${dossier.assessment_error}` : '.'} Sistem mencoba lagi otomatis sampai 3
              kali; setelah itu gunakan &ldquo;Minta penilaian ulang&rdquo;.
            </p>
          ) : !isScored ? (
            <div className="rv card p-5 flex items-center gap-4">
              <span aria-hidden="true" className="w-6 h-6 rounded-full border-[2.4px] border-accent border-r-transparent animate-spin flex-shrink-0" />
              <p className="m-0 text-[15px] text-slate-700">Penilaian AI sedang berjalan. Skor muncul otomatis setelah selesai.</p>
            </div>
          ) : null}

          <section className={`rv d3 ${card}`} aria-labelledby="ringkasan">
            <div className="flex flex-wrap justify-between gap-2 items-center">
              <h2 id="ringkasan" className={cardTitle}>Ringkasan</h2>
              {dossier.final_score !== null && (
                <span className="inline-flex items-center px-2.5 py-1 rounded-full bg-violet-50 text-violet-700 text-[13px] font-semibold">
                  {dossier.narrative_source ? 'Ditulis AI' : 'Disusun sistem'}
                </span>
              )}
            </div>
            <p className="m-0 text-base sm:text-[17px] leading-[1.7] text-slate-700">{dossier.executive_summary}</p>
            {dossier.final_score !== null && (
              <p className="m-0 -mt-2 text-sm text-slate-600">
                {dossier.narrative_source
                  ? `Penjelasan ditulis AI (${dossier.narrative_source}) dari hasil penilaian. Semua angka berasal dari Jev.`
                  : 'Penjelasan disusun sistem dari hasil penilaian Jev.'}
              </p>
            )}
            <div className="grid gap-4 grid-cols-1 md:grid-cols-2">
              <div className="rounded-2xl bg-emerald-50 p-[18px] flex flex-col gap-2.5">
                <h3 className="m-0 text-[15px] font-bold text-emerald-800 flex items-center gap-2">
                  <CheckCircle2 aria-hidden="true" className="w-4 h-4" />
                  <span>Kelebihan ({dossier.kelebihan.length})</span>
                </h3>
                <ul className="m-0 pl-5 list-disc flex flex-col gap-1.5 text-[15px] leading-normal text-emerald-950">
                  {dossier.kelebihan.map((item, idx) => (
                    <li key={idx}>{item}</li>
                  ))}
                </ul>
              </div>
              <div className="rounded-2xl bg-red-50 p-[18px] flex flex-col gap-2.5">
                <h3 className="m-0 text-[15px] font-bold text-red-700 flex items-center gap-2">
                  <AlertTriangle aria-hidden="true" className="w-4 h-4" />
                  <span>Kekurangan ({dossier.kekurangan.length})</span>
                </h3>
                <ul className="m-0 pl-5 list-disc flex flex-col gap-1.5 text-[15px] leading-normal text-red-950">
                  {dossier.kekurangan.map((item, idx) => (
                    <li key={idx}>{item}</li>
                  ))}
                </ul>
              </div>
            </div>
          </section>

          {dossier.sub_scores && (
            <section className={`rv d4 ${card}`} aria-labelledby="rincian">
              <h2 id="rincian" className={cardTitle}>
                Skor per kriteria{isProgram && primaryTitle ? `: ${primaryTitle}` : ''}
              </h2>
              {DIMENSIONS.map(({ key, label }, i) => {
                const value = dossier.sub_scores ? Math.round(dossier.sub_scores[key]) : 0;
                return (
                  <div key={key} className="flex flex-col gap-2">
                    <div className="flex justify-between gap-3 text-[15px]">
                      <span className="font-semibold text-slate-800">{label}</span>
                      <span className="font-display font-extrabold text-[17px] tabular-nums text-slate-900">{value}</span>
                    </div>
                    <div role="img" aria-label={`${label}: ${value} dari 100`}>
                      <FillBar value={value} color={value >= 75 ? '#2563EB' : '#60A5FA'} delayMs={500 + i * 120} />
                    </div>
                  </div>
                );
              })}
              <p className="m-0 text-sm text-slate-600">
                {isProgram
                  ? 'Rincian untuk opsi utama. Skor utama tetap dari penilaian ringkasan persyaratan tiap opsi, bukan dari subskor ini.'
                  : 'Skor akhir ditentukan model AI dengan bobot kriteria sebagai pedoman, bukan dijumlahkan dari subskor.'}
              </p>
            </section>
          )}

          {isScored && <AssessmentTracePanel key={`${dossier.application_id}-${dossier.assessment_id}`} applicationId={dossier.application_id} />}

          {isProgram && (
            <section className={`rv d5 ${card}`} aria-labelledby="program">
              <h2 id="program" className={cardTitle}>Skor tiap posisi di program ini</h2>
              <ul className="list-none m-0 p-0 flex flex-col gap-3">
                {dossier.program_options!.map((opt) => (
                  <li
                    key={opt.vacancy_id ?? opt.position_title}
                    className="p-4 rounded-2xl border border-slate-200 bg-slate-50/70 flex items-start justify-between gap-4"
                  >
                    <div className="flex flex-col gap-1 min-w-0">
                      <p className="m-0 font-semibold text-slate-900">
                        {opt.priority_level ? `Prioritas ${opt.priority_level}: ` : ''}
                        {opt.position_title}
                        {opt.is_auto_priority && <span className="ml-2 text-[13px] font-normal text-slate-600">(dipilih sistem)</span>}
                      </p>
                      <p className="m-0 text-sm text-slate-600">{opt.brief_rationale}</p>
                    </div>
                    <span className="font-display font-extrabold text-xl text-slate-900 tabular-nums whitespace-nowrap">
                      {opt.score}
                      {opt.is_fallback_score && (
                        <span
                          className="ml-1 text-[13px] font-normal text-amber-800"
                          title="Posisi ini gagal dinilai AI; skornya 85% dari skor posisi utama"
                        >
                          (85%)
                        </span>
                      )}
                    </span>
                  </li>
                ))}
              </ul>
            </section>
          )}
        </div>

        <aside className="flex-[1_1_300px] lg:max-w-[380px] min-w-0 flex flex-col gap-6">
          <section className={`rv d3 ${card} !p-6 !gap-4`} aria-labelledby="ubah-tahap">
            <h2 id="ubah-tahap" className="m-0 font-display text-lg font-bold text-slate-900">Ubah tahap</h2>
            <CustomSelect
              label="Status kandidat"
              options={STAGE_OPTIONS}
              value={nextStage}
              disabled={hrBusy}
              onChange={(val) => setNextStage(val as RecruitmentStage)}
            />
            <div>
              <label htmlFor="stage-note" className="field-label">
                Catatan (opsional)
              </label>
              <textarea
                id="stage-note"
                rows={2}
                value={stageNote}
                maxLength={500}
                onChange={(e) => setStageNote(e.target.value)}
                placeholder={nextStage === 'Ditolak' ? 'Alasan penolakan' : 'Misalnya hasil asesmen'}
                className="field resize-y"
              />
            </div>
            <button
              type="button"
              disabled={hrBusy || nextStage === dossier.evaluation_stage}
              onClick={saveStage}
              className="btn btn-primary w-full"
            >
              Simpan status
            </button>
            {hrError && (
              <p role="alert" className="m-0 text-sm text-red-700">
                {hrError}
              </p>
            )}
            {history.length > 0 && (
              <div className="pt-4 border-t border-slate-100 flex flex-col gap-3">
                <p className="m-0 text-sm font-semibold text-slate-700">Riwayat status</p>
                <ol className="list-none m-0 p-0 flex flex-col gap-3.5">
                  {history.map((h, i) => (
                    <li key={i} className="flex gap-3">
                      <span
                        aria-hidden="true"
                        className={`w-2.5 h-2.5 mt-1.5 rounded-full flex-shrink-0 ${i === history.length - 1 ? 'bg-accent' : 'bg-slate-300'}`}
                      />
                      <span className="flex flex-col gap-0.5 text-sm">
                        <span className="text-slate-700">
                          {h.from_stage ?? '—'} → <strong className="text-slate-900">{h.to_stage}</strong>
                          {h.changed_by ? ` oleh ${h.changed_by}` : ''}
                          {h.note ? `. ${h.note}` : ''}
                        </span>
                        {h.changed_at && (
                          <span className="text-[13px] text-slate-600 tabular-nums">
                            {new Date(h.changed_at).toLocaleString('id-ID')}
                          </span>
                        )}
                      </span>
                    </li>
                  ))}
                </ol>
              </div>
            )}
          </section>

          <section className={`rv d4 ${card} !p-6 !gap-4`} aria-labelledby="berkas-cv">
            <h2 id="berkas-cv" className="m-0 font-display text-lg font-bold text-slate-900">Berkas CV</h2>
            {cvInfo === undefined ? (
              <p className="m-0 text-sm text-slate-600">Memuat…</p>
            ) : cvInfo ? (
              <>
                <p className="m-0 flex items-center gap-2 text-sm text-slate-700 min-w-0">
                  <FileText aria-hidden="true" className="w-4 h-4 text-slate-600 flex-shrink-0" />
                  <span className="break-all">{cvInfo.filename}</span>
                </p>
                <div className="flex flex-col gap-2">
                  {cvInfo.content_type === 'application/pdf' && (
                    <a
                      href={cvDownloadUrl('recruiter', dossier.application_id, true)}
                      target="_blank"
                      rel="noreferrer"
                      className="btn btn-secondary w-full"
                    >
                      <ExternalLink aria-hidden="true" className="w-4 h-4" />
                      <span>Lihat CV</span>
                    </a>
                  )}
                  <a href={cvDownloadUrl('recruiter', dossier.application_id)} download className="btn btn-secondary w-full">
                    <Download aria-hidden="true" className="w-4 h-4" />
                    <span>Unduh CV</span>
                  </a>
                </div>
              </>
            ) : (
              <p className="m-0 text-sm text-slate-600">Tidak ada CV yang tersimpan untuk lamaran ini.</p>
            )}
          </section>

          <section className={`rv d4 ${card} !p-6 !gap-4`} aria-labelledby="formulir">
            <h2 id="formulir" className="m-0 font-display text-lg font-bold text-slate-900">Formulir lamaran</h2>
            <p className="m-0 text-[13px] leading-normal text-slate-600">
              Isian lengkap seperti yang dikirim pelamar, termasuk nama dan kontak. Setiap pembukaan dicatat.
            </p>
            <button
              type="button"
              onClick={() => setFormOpen(true)}
              aria-haspopup="dialog"
              className="btn btn-secondary w-full"
            >
              <span>Buka formulir</span>
            </button>
          </section>

          <section className={`rv d5 ${card} !p-6 !gap-3`} aria-labelledby="penilaian">
            <h2 id="penilaian" className="m-0 font-display text-lg font-bold text-slate-900">Penilaian</h2>
            <p className="m-0 text-sm leading-relaxed text-slate-600">{engineLabel}</p>
            <button
              type="button"
              disabled={hrBusy}
              onClick={() => runHrAction(() => reassessCandidate(dossier.application_id))}
              className="btn btn-secondary w-full"
            >
              <RefreshCw aria-hidden="true" className={`w-4 h-4 ${hrBusy ? 'animate-spin' : ''}`} />
              <span>Minta penilaian ulang</span>
            </button>
          </section>
        </aside>
      </main>
      {formOpen && <ApplicationFormDialog applicationId={dossier.application_id} onClose={() => setFormOpen(false)} />}
    </>
  );
};
