import React, { useState, useEffect } from 'react';
import {
  X,
  ShieldCheck,
  CheckCircle2,
  AlertTriangle,
  Lock,
  Unlock,
  Mail,
  Copy,
  Check,
  MessageCircle,
} from 'lucide-react';
import type { CandidateScoreDossier, HRContactInfo, RecruitmentStage, StageHistoryEntry } from '../../types';
import {
  getVisualBandColor,
  getCampusTierMeta,
  getRecruitmentStageBadge,
} from '../../utils/formatters';
import { CustomSelect } from '../ui/CustomSelect';
import {
  fetchQuarantinedContact,
  fetchStageHistory,
  reassessCandidate,
  updateCandidateStage,
} from '../../services/api';

interface DossierModalProps {
  dossier: CandidateScoreDossier;
  onClose: () => void;
  onUpdated: (dossier: CandidateScoreDossier) => void;
}

const STAGE_OPTIONS: { value: RecruitmentStage; label: string }[] = [
  { value: 'Seleksi', label: 'Seleksi' },
  { value: 'Asesmen', label: 'Asesmen' },
  { value: 'Interview', label: 'Interview' },
  { value: 'SPK', label: 'SPK' },
  { value: 'Ditolak', label: 'Ditolak' },
];

const DIMENSIONS = [
  { key: 'score_skills', label: '1. Keahlian & Kompetensi' },
  { key: 'score_experience', label: '2. Pengalaman Kerja' },
  { key: 'score_education', label: '3. Pendidikan & IPK' },
  { key: 'score_preference', label: '4. Preferensi & Kondisi Kerja' },
] as const;

export const DossierModal: React.FC<DossierModalProps> = ({ dossier, onClose, onUpdated }) => {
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
      setHrError(err instanceof Error ? err.message : 'Aksi HR gagal.');
    } finally {
      setHrBusy(false);
    }
  };

  const saveStage = async () => {
    await runHrAction(() => updateCandidateStage(dossier.application_id, nextStage, stageNote));
    setStageNote('');
  };

  const [isContactUnlocked, setIsContactUnlocked] = useState(false);
  const [isLoadingContact, setIsLoadingContact] = useState(false);
  const [contactData, setContactData] = useState<HRContactInfo | null>(null);
  const [contactError, setContactError] = useState<string | null>(null);
  const [copiedPhone, setCopiedPhone] = useState(false);
  const [copiedEmail, setCopiedEmail] = useState(false);

  // Close on Escape key
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [onClose]);

  const bandMeta = getVisualBandColor(dossier.visual_band);
  const tierMeta = getCampusTierMeta(dossier.resolved_campus_tier);
  const stageMeta = getRecruitmentStageBadge(dossier.evaluation_stage);

  const isScored = dossier.final_score !== null;
  const engineLabel =
    dossier.scoring_engine === 'jev'
      ? 'Dinilai model AI Jev (TypeSafe)'
      : 'Dinilai mesin legacy (pencocokan teks, belum sesuai Rule Screening)';

  const handleUnlockContact = async () => {
    if (contactData) {
      setIsContactUnlocked(true);
      return;
    }

    setIsLoadingContact(true);
    setContactError(null);
    try {
      const data = await fetchQuarantinedContact(dossier.application_id);
      setContactData(data);
      setIsContactUnlocked(true);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Gagal mengakses data kontak terisolasi.';
      setContactError(msg);
    } finally {
      setIsLoadingContact(false);
    }
  };

  const copyPhone = (text: string) => {
    navigator.clipboard.writeText(text);
    setCopiedPhone(true);
    setTimeout(() => setCopiedPhone(false), 2000);
  };

  const copyEmail = (text: string) => {
    navigator.clipboard.writeText(text);
    setCopiedEmail(true);
    setTimeout(() => setCopiedEmail(false), 2000);
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-3 sm:p-5 bg-black/60 backdrop-blur-md overflow-y-auto animate-in fade-in duration-150">
      <div className="relative w-full max-w-4xl my-auto rounded-2xl border border-[#D5DFD9] bg-[#FCFDFC] p-6 shadow-tactile-lg text-[#13221C] space-y-6 max-h-[92vh] overflow-y-auto">
        {/* Header Modal Bar */}
        <div className="flex items-start justify-between gap-4 border-b border-[#D5DFD9] pb-4">
          <div className="space-y-1">
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-mono text-sm font-bold px-2.5 py-0.5 rounded bg-[#EBF6EF] text-[#124B2E] border border-[#BBE5CD]">
                {dossier.application_id}
              </span>
              <span className={`px-2.5 py-0.5 rounded-full text-xs font-semibold border ${stageMeta.badgeClass}`}>
                {stageMeta.label}
              </span>
              <span className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-semibold border ${bandMeta.bg} ${bandMeta.text} ${bandMeta.border}`}>
                <span className={`w-1.5 h-1.5 rounded-full ${bandMeta.dot}`} />
                <span>Band: {dossier.visual_band}</span>
              </span>
            </div>
            <h2 className="text-xl font-bold text-[#13221C] pt-1">
              Dossier Penilaian Kualifikasi: {dossier.vacancy_id}
            </h2>
            <p className="text-xs text-[#385145] font-mono">{engineLabel}</p>
          </div>

          <button
            type="button"
            onClick={onClose}
            className="p-1.5 rounded-lg text-[#385145] hover:text-[#13221C] hover:bg-[#EBF1EE] transition-colors"
            aria-label="Tutup Dossier"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Aggregate Score & Quick Summary Banner */}
        <div className="p-4 rounded-xl border border-[#D5DFD9] bg-[#F5F8F6] flex flex-col md:flex-row items-center justify-between gap-4 shadow-tactile-sm">
          <div className="flex items-center gap-4">
            <div className={`p-4 rounded-xl border ${bandMeta.bg} ${bandMeta.border} text-center min-w-[110px] shadow-tactile-sm`}>
              <span className="text-[10px] font-mono uppercase tracking-wider text-[#385145] block mb-0.5">
                Skor Agregat
              </span>
              <span className="text-3xl font-extrabold font-mono text-[#13221C] tabular-nums">
                {dossier.final_score ?? '—'}
              </span>
              <span className="text-[11px] font-mono text-[#385145] block">/ 100</span>
            </div>

            <div className="space-y-1">
              <span className="text-xs font-bold text-[#13221C]">
                Status Klasifikasi:
              </span>
              <div className="flex flex-wrap items-center gap-2">
                <span className={`text-xs font-mono font-semibold px-2 py-0.5 rounded border ${bandMeta.border} ${bandMeta.text}`}>
                  Kategori {dossier.visual_band}
                </span>
                <span className={`text-xs font-mono px-2 py-0.5 rounded border ${tierMeta.badgeClass}`}>
                  {tierMeta.label}
                </span>
              </div>
              <p className="text-xs text-[#385145] max-w-lg leading-relaxed pt-1">
                {dossier.executive_summary}
              </p>
              {dossier.final_score !== null && (
                <p className="text-[11px] text-[#385145] max-w-lg">
                  {dossier.narrative_source
                    ? `Ringkasan, kelebihan, dan kekurangan ditulis AI (${dossier.narrative_source}) dari hasil penilaian Jev. Angka tetap dari Jev.`
                    : 'Ringkasan, kelebihan, dan kekurangan disusun sistem dari hasil penilaian Jev.'}
                </p>
              )}
            </div>
          </div>
        </div>

        {/* Aksi HR: status manual dan penilaian ulang (Rule Bagian 1 poin 5, Bagian 6) */}
        <div className="p-4 rounded-xl border border-[#D5DFD9] bg-[#FCFDFC] space-y-3">
          <div className="flex flex-col sm:flex-row sm:items-end gap-3">
            <div className="sm:w-56">
              <CustomSelect
                label="Status kandidat"
                options={STAGE_OPTIONS}
                value={nextStage}
                disabled={hrBusy}
                onChange={(val) => setNextStage(val as RecruitmentStage)}
              />
            </div>
            <div className="flex-1">
              <label htmlFor="stage-note" className="block text-xs font-semibold text-[#2D4439] mb-1">
                Catatan (opsional)
              </label>
              <input
                id="stage-note"
                value={stageNote}
                maxLength={500}
                onChange={(e) => setStageNote(e.target.value)}
                placeholder={nextStage === 'Ditolak' ? 'Alasan penolakan' : 'Misalnya hasil asesmen'}
                className="w-full px-3 py-2 rounded-lg bg-[#FCFDFC] border border-[#D5DFD9] text-sm text-[#13221C] focus:border-[#1B4938] outline-none"
              />
            </div>
            <button
              type="button"
              disabled={hrBusy || nextStage === dossier.evaluation_stage}
              onClick={saveStage}
              className="px-4 py-2.5 rounded-lg bg-[#1B4938] hover:bg-[#265B46] text-white text-xs font-bold disabled:opacity-50"
            >
              Simpan status
            </button>
            <button
              type="button"
              disabled={hrBusy}
              onClick={() => runHrAction(() => reassessCandidate(dossier.application_id))}
              className="px-4 py-2.5 rounded-lg border border-[#D5DFD9] bg-[#EBF1EE] hover:bg-[#D5DFD9] text-[#13221C] text-xs font-semibold disabled:opacity-50"
            >
              Minta penilaian ulang
            </button>
          </div>
          {hrError && <p role="alert" className="text-xs text-[#8C1819]">{hrError}</p>}
          {history.length > 0 && (
            <div className="pt-1">
              <p className="text-xs font-semibold text-[#2D4439] mb-1">Riwayat status</p>
              <ol className="space-y-1 text-xs text-[#385145]">
                {history.map((h, i) => (
                  <li key={i}>
                    <span className="font-mono">{h.changed_at ? new Date(h.changed_at).toLocaleString('id-ID') : ''}</span>{' '}
                    {h.from_stage ?? '—'} → <strong className="text-[#13221C]">{h.to_stage}</strong>
                    {h.changed_by ? ` oleh ${h.changed_by}` : ''}
                    {h.note ? ` — ${h.note}` : ''}
                  </li>
                ))}
              </ol>
            </div>
          )}
        </div>

        {/* Subskor 4 kriteria. Lowongan program: rincian opsi utama saja */}
        {dossier.sub_scores && (
          <div className="space-y-3">
            <h3 className="text-xs font-bold uppercase tracking-wider text-[#13221C] font-mono">
              Subskor 4 Kriteria{isProgram && primaryTitle ? ` · ${primaryTitle}` : ''}
            </h3>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
              {DIMENSIONS.map(({ key, label }) => {
                const value = dossier.sub_scores ? dossier.sub_scores[key] : 0;
                return (
                  <div
                    key={key}
                    className="p-3.5 rounded-xl border border-[#D5DFD9] bg-[#FCFDFC] space-y-2 shadow-tactile-sm"
                  >
                    <span className="text-xs font-bold text-[#1B4938] block">{label}</span>
                    <span className="text-xl font-bold font-mono text-[#13221C] tabular-nums block">
                      {Math.round(value)}
                    </span>
                    <div className="w-full h-1.5 bg-[#EBF1EE] rounded-full overflow-hidden">
                      <div className="h-full bg-[#1B4938] rounded-full" style={{ width: `${value}%` }} />
                    </div>
                  </div>
                );
              })}
            </div>
            <p className="text-[11px] text-[#385145]">
              {isProgram
                ? 'Rincian untuk opsi utama. Skor utama tetap dari penilaian ringkasan persyaratan tiap opsi, bukan dari subskor ini.'
                : 'Skor akhir ditentukan model AI dengan bobot kriteria sebagai pedoman, bukan dijumlahkan dari subskor.'}
            </p>
          </div>
        )}

        {/* Skor semua opsi posisi (lowongan program, Rule Bagian 7) */}
        {(dossier.program_options?.length ?? 0) > 0 && (
          <div className="space-y-3">
            <h3 className="text-xs font-bold uppercase tracking-wider text-[#13221C] font-mono">
              Skor Semua Opsi Posisi Program
            </h3>
            <ul className="divide-y divide-[#E2E9E5] rounded-xl border border-[#D5DFD9]">
              {dossier.program_options!.map((opt) => (
                <li key={opt.vacancy_id ?? opt.position_title} className="p-3 flex items-start justify-between gap-3 text-xs">
                  <div className="space-y-0.5">
                    <p className="font-semibold text-[#13221C]">
                      {opt.priority_level ? `Prioritas ${opt.priority_level}: ` : ''}
                      {opt.position_title}
                      {opt.is_auto_priority && (
                        <span className="ml-2 text-[10px] font-mono text-[#385145]">(ditetapkan sistem)</span>
                      )}
                    </p>
                    <p className="text-[#385145]">{opt.brief_rationale}</p>
                  </div>
                  <span className="font-mono font-bold text-[#13221C] tabular-nums">
                    {opt.score}
                    {opt.is_fallback_score && (
                      <span className="ml-1 text-[10px] font-normal text-[#7A3E02]">85%</span>
                    )}
                  </span>
                </li>
              ))}
            </ul>
          </div>
        )}

        {dossier.is_stale && (
          <p className="p-4 rounded-xl border border-[#F8D8A7] bg-[#FEF6E8] text-xs text-[#7A3E02]">
            Skor ini usang: persyaratan atau bobot lowongan berubah setelah kandidat dinilai. Minta penilaian ulang
            untuk skor dengan persyaratan terbaru.
          </p>
        )}

        {!isScored && dossier.assessment_status === 'gagal' ? (
          <p role="alert" className="p-4 rounded-xl border border-[#F2C4C4] bg-[#FDEEEE] text-xs text-[#8C1819]">
            Penilaian AI gagal ({dossier.assessment_attempts ?? 0} kali percobaan)
            {dossier.assessment_error ? `: ${dossier.assessment_error}` : '.'} Sistem mencoba lagi otomatis sampai 3
            kali; setelah itu gunakan &ldquo;Minta penilaian ulang&rdquo;.
          </p>
        ) : !isScored ? (
          <p className="p-4 rounded-xl border border-[#D5DFD9] bg-[#F5F8F6] text-xs text-[#385145]">
            Penilaian AI sedang berjalan. Skor muncul otomatis setelah selesai.
          </p>
        ) : null}

        {/* Dual Qualitative Comparison Grid: Strengths vs Gaps */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {/* Kelebihan (Strengths) */}
          <div className="p-4 rounded-xl border border-[#BBE5CD] bg-[#EBF6EF] space-y-3 shadow-tactile-sm">
            <h4 className="text-xs font-bold uppercase tracking-wider text-[#124B2E] flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4 text-[#1B6C47]" />
              <span>Keunggulan &amp; Kekuatan Utama ({dossier.kelebihan.length})</span>
            </h4>
            <ul className="space-y-2 text-xs text-[#13221C]">
              {dossier.kelebihan.map((item, idx) => (
                <li key={idx} className="flex items-start gap-2">
                  <span className="text-[#1B6C47] font-bold mt-0.5">•</span>
                  <span className="leading-relaxed">{item}</span>
                </li>
              ))}
            </ul>
          </div>

          {/* Catatan Kesenjangan (Gaps / Weaknesses) */}
          <div className="p-4 rounded-xl border border-[#F8D8A7] bg-[#FEF6E8] space-y-3 shadow-tactile-sm">
            <h4 className="text-xs font-bold uppercase tracking-wider text-[#7A3E02] flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 text-[#8A4C05]" />
              <span>Catatan Kesenjangan / Kualifikasi ({dossier.kekurangan.length})</span>
            </h4>
            <ul className="space-y-2 text-xs text-[#13221C]">
              {dossier.kekurangan.map((item, idx) => (
                <li key={idx} className="flex items-start gap-2">
                  <span className="text-[#8A4C05] font-bold mt-0.5">•</span>
                  <span className="leading-relaxed">{item}</span>
                </li>
              ))}
            </ul>
          </div>
        </div>

        {/* PROTECTED PII DRAWER / SECTION (ANTI-BIAS GATE) */}
        <div className="p-4 rounded-xl border border-[#D5DFD9] bg-[#F5F8F6] space-y-3 shadow-tactile-sm">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div className="flex items-center gap-2.5">
              <div className="w-8 h-8 rounded-lg bg-[#EBF1EE] border border-[#D5DFD9] flex items-center justify-center text-[#2D4439]">
                {isContactUnlocked ? (
                  <Unlock className="w-4 h-4 text-[#1B6C47]" />
                ) : (
                  <Lock className="w-4 h-4 text-[#385145]" />
                )}
              </div>
              <div>
                <h4 className="text-xs font-bold text-[#13221C] flex items-center gap-1.5">
                  <span>Informasi Kontak Pribadi Pelamar</span>
                  <span className="text-[10px] font-mono px-1.5 py-0.2 rounded bg-[#EBF1EE] text-[#2D4439] border border-[#D5DFD9]">
                    Akses Terisolasi HR
                  </span>
                </h4>
                <p className="text-[11px] text-[#385145]">
                  Data dikarantina agar proses evaluasi AI murni objektif tanpa bias nama, gender, atau kontak.
                </p>
              </div>
            </div>

            <div>
              {isContactUnlocked ? (
                <button
                  type="button"
                  onClick={() => setIsContactUnlocked(false)}
                  className="px-3 py-1.5 rounded-lg bg-[#EBF1EE] hover:bg-[#D5DFD9] text-[#2D4439] text-xs font-semibold border border-[#D5DFD9] transition-colors"
                >
                  Kunci Kembali
                </button>
              ) : (
                <button
                  type="button"
                  onClick={handleUnlockContact}
                  disabled={isLoadingContact}
                  className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg bg-[#1B4938] hover:bg-[#265B46] text-white text-xs font-bold shadow-tactile transition-colors disabled:opacity-50"
                >
                  <Unlock className="w-3.5 h-3.5" />
                  <span>
                    {isLoadingContact ? 'Membuka Akses...' : 'Buka Data Kontak HR'}
                  </span>
                </button>
              )}
            </div>
          </div>

          {contactError && (
            <p className="text-xs text-[#8C1819] pt-1">{contactError}</p>
          )}

          {/* Unlocked Contact Details */}
          {isContactUnlocked && contactData && (
            <div className="pt-3 border-t border-[#D5DFD9] grid grid-cols-1 md:grid-cols-3 gap-3 animate-in fade-in duration-150 text-xs font-mono">
              <div className="p-3 rounded-lg bg-[#FCFDFC] border border-[#D5DFD9] shadow-tactile-sm">
                <span className="text-[#385145] text-[10px] block mb-1">
                  NAMA LENGKAP PELAMAR:
                </span>
                <span className="text-[#13221C] font-bold font-sans text-sm block">
                  {contactData.full_name}
                </span>
              </div>

              <div className="p-3 rounded-lg bg-[#FCFDFC] border border-[#D5DFD9] space-y-1.5 shadow-tactile-sm">
                <span className="text-[#385145] text-[10px] block">
                  WHATSAPP / NO. TELEPON:
                </span>
                <div className="flex items-center justify-between">
                  <span className="text-[#1B4938] font-bold">
                    {contactData.phone_number}
                  </span>
                  <div className="flex items-center gap-1">
                    <button
                      type="button"
                      onClick={() => copyPhone(contactData.phone_number)}
                      className="p-1 rounded hover:bg-[#EBF1EE] text-[#385145] hover:text-[#13221C]"
                      title="Salin Nomor"
                    >
                      {copiedPhone ? (
                        <Check className="w-3.5 h-3.5 text-[#1B6C47]" />
                      ) : (
                        <Copy className="w-3.5 h-3.5" />
                      )}
                    </button>
                    {contactData.phone_number && (
                      <a
                        href={`https://wa.me/${contactData.phone_number.replace(/^0/, '62')}`}
                        target="_blank"
                        rel="noreferrer"
                        className="p-1 rounded hover:bg-[#EBF1EE] text-[#1B6C47] hover:text-[#124B2E]"
                        title="Chat WhatsApp"
                      >
                        <MessageCircle className="w-3.5 h-3.5" />
                      </a>
                    )}
                  </div>
                </div>
              </div>

              <div className="p-3 rounded-lg bg-[#FCFDFC] border border-[#D5DFD9] space-y-1.5 shadow-tactile-sm">
                <span className="text-[#385145] text-[10px] block">
                  ALAMAT EMAIL:
                </span>
                <div className="flex items-center justify-between">
                  <span className="text-[#13221C] truncate mr-2">
                    {contactData.email_address}
                  </span>
                  <div className="flex items-center gap-1">
                    <button
                      type="button"
                      onClick={() => copyEmail(contactData.email_address)}
                      className="p-1 rounded hover:bg-[#EBF1EE] text-[#385145] hover:text-[#13221C]"
                      title="Salin Email"
                    >
                      {copiedEmail ? (
                        <Check className="w-3.5 h-3.5 text-[#1B6C47]" />
                      ) : (
                        <Copy className="w-3.5 h-3.5" />
                      )}
                    </button>
                    <a
                      href={`mailto:${contactData.email_address}`}
                      className="p-1 rounded hover:bg-[#EBF1EE] text-[#1B4938] hover:text-[#265B46]"
                      title="Kirim Email"
                    >
                      <Mail className="w-3.5 h-3.5" />
                    </a>
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Footer Modal Actions */}
        <div className="pt-2 flex items-center justify-between border-t border-[#D5DFD9]">
          <div className="flex items-center gap-2 text-xs text-[#385145]">
            <ShieldCheck className="w-4 h-4 text-[#1B6C47]" />
            <span>Kandidat telah lolos verifikasi PII karantina</span>
          </div>

          <button
            type="button"
            onClick={onClose}
            className="px-5 py-2 rounded-lg bg-[#EBF1EE] hover:bg-[#D5DFD9] text-[#2D4439] hover:text-[#13221C] text-xs font-semibold transition-colors border border-[#D5DFD9]"
          >
            Tutup Dossier
          </button>
        </div>
      </div>
    </div>
  );
};
