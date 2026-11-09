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
import type { CandidateScoreDossier, QuarantinedPersonalInfo } from '../../types';
import {
  getVisualBandColor,
  getCampusTierMeta,
  getRecruitmentStageBadge,
} from '../../utils/formatters';
import { fetchQuarantinedContact } from '../../services/api';

interface DossierModalProps {
  dossier: CandidateScoreDossier;
  onClose: () => void;
}

export const DossierModal: React.FC<DossierModalProps> = ({ dossier, onClose }) => {
  const [isContactUnlocked, setIsContactUnlocked] = useState(false);
  const [isLoadingContact, setIsLoadingContact] = useState(false);
  const [contactData, setContactData] = useState<QuarantinedPersonalInfo | null>(null);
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

  // 4-Dimension Contributions
  const skillsContrib = ((dossier.sub_scores.score_skills * 0.4)).toFixed(1);
  const expContrib = ((dossier.sub_scores.score_experience * 0.35)).toFixed(1);
  const eduContrib = ((dossier.sub_scores.score_education * 0.15)).toFixed(1);
  const prefContrib = ((dossier.sub_scores.score_preference * 0.1)).toFixed(1);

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
    <div className="fixed inset-0 z-50 flex items-center justify-center p-3 sm:p-5 bg-black/85 backdrop-blur-md overflow-y-auto animate-in fade-in duration-150">
      <div className="relative w-full max-w-4xl my-auto rounded-2xl border border-tig-border bg-tig-surfaceCard p-6 shadow-tactile-lg text-slate-100 space-y-6 max-h-[92vh] overflow-y-auto">
        {/* Header Modal Bar */}
        <div className="flex items-start justify-between gap-4 border-b border-tig-border pb-4">
          <div className="space-y-1">
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-mono text-sm font-bold px-2.5 py-0.5 rounded bg-sky-950 text-sky-400 border border-sky-800">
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
            <h2 className="text-xl font-bold text-white pt-1">
              Dossier Penilaian Kualifikasi: {dossier.vacancy_id}
            </h2>
            <p className="text-xs text-slate-400 font-mono">
              Engine Evaluasi Deterministik RFC SPEC-TIG-2026-RECRUIT-01
            </p>
          </div>

          <button
            type="button"
            onClick={onClose}
            className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition-colors"
            aria-label="Tutup Dossier"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Aggregate Score & Quick Summary Banner */}
        <div className="p-4 rounded-xl border border-slate-800 bg-tig-surfaceElevated flex flex-col md:flex-row items-center justify-between gap-4">
          <div className="flex items-center gap-4">
            <div className={`p-4 rounded-xl border ${bandMeta.bg} ${bandMeta.border} text-center min-w-[110px]`}>
              <span className="text-[10px] font-mono uppercase tracking-wider text-slate-400 block mb-0.5">
                Skor Agregat
              </span>
              <span className="text-3xl font-extrabold font-mono text-white tabular-nums">
                {dossier.final_score}
              </span>
              <span className="text-[11px] font-mono text-slate-400 block">/ 100</span>
            </div>

            <div className="space-y-1">
              <span className="text-xs font-bold text-slate-200">
                Status Klasifikasi:
              </span>
              <div className="flex flex-wrap items-center gap-2">
                <span className={`text-xs font-mono font-semibold px-2 py-0.5 rounded border ${bandMeta.border} ${bandMeta.text}`}>
                  Band {dossier.visual_band} ({dossier.final_score >= 80 ? 'Direkomendasikan Lanjut' : dossier.final_score >= 50 ? 'Dipertimbangkan' : 'Tidak Memenuhi Ambang'})
                </span>
                <span className={`text-xs font-mono px-2 py-0.5 rounded border ${tierMeta.badgeClass}`}>
                  {tierMeta.label}
                </span>
              </div>
              <p className="text-xs text-slate-400 max-w-lg leading-relaxed pt-1">
                {dossier.executive_summary}
              </p>
            </div>
          </div>
        </div>

        {/* 4-Dimension Breakdown Cards (Official TIG Weights) */}
        <div className="space-y-3">
          <h3 className="text-xs font-bold uppercase tracking-wider text-slate-400 font-mono">
            Breakdown Evaluasi 4-Dimensi Rubrik Resmi:
          </h3>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
            {/* Dimensi 1: Keahlian (Bobot 40%) */}
            <div className="p-3.5 rounded-xl border border-slate-800 bg-tig-surface/80 space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-sky-400 truncate">
                  1. Keahlian &amp; Stack
                </span>
                <span className="text-[10px] font-mono px-1.5 py-0.2 rounded bg-sky-950 text-sky-300 border border-sky-800">
                  40%
                </span>
              </div>
              <div className="flex items-baseline justify-between font-mono">
                <span className="text-xl font-bold text-white tabular-nums">
                  {Math.round(dossier.sub_scores.score_skills)}
                </span>
                <span className="text-xs text-slate-500">
                  +{skillsContrib} poin
                </span>
              </div>
              <div className="w-full h-1.5 bg-slate-800 rounded-full overflow-hidden">
                <div
                  className="h-full bg-sky-500 rounded-full"
                  style={{ width: `${dossier.sub_scores.score_skills}%` }}
                />
              </div>
            </div>

            {/* Dimensi 2: Pengalaman (Bobot 35%) */}
            <div className="p-3.5 rounded-xl border border-slate-800 bg-tig-surface/80 space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-amber-400 truncate">
                  2. Pengalaman Kerja
                </span>
                <span className="text-[10px] font-mono px-1.5 py-0.2 rounded bg-amber-950 text-amber-300 border border-amber-800">
                  35%
                </span>
              </div>
              <div className="flex items-baseline justify-between font-mono">
                <span className="text-xl font-bold text-white tabular-nums">
                  {Math.round(dossier.sub_scores.score_experience)}
                </span>
                <span className="text-xs text-slate-500">
                  +{expContrib} poin
                </span>
              </div>
              <div className="w-full h-1.5 bg-slate-800 rounded-full overflow-hidden">
                <div
                  className="h-full bg-amber-500 rounded-full"
                  style={{ width: `${dossier.sub_scores.score_experience}%` }}
                />
              </div>
            </div>

            {/* Dimensi 3: Pendidikan (Bobot 15%) */}
            <div className="p-3.5 rounded-xl border border-slate-800 bg-tig-surface/80 space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-emerald-400 truncate">
                  3. Pendidikan &amp; IPK
                </span>
                <span className="text-[10px] font-mono px-1.5 py-0.2 rounded bg-emerald-950 text-emerald-300 border border-emerald-800">
                  15%
                </span>
              </div>
              <div className="flex items-baseline justify-between font-mono">
                <span className="text-xl font-bold text-white tabular-nums">
                  {Math.round(dossier.sub_scores.score_education)}
                </span>
                <span className="text-xs text-slate-500">
                  +{eduContrib} poin
                </span>
              </div>
              <div className="w-full h-1.5 bg-slate-800 rounded-full overflow-hidden">
                <div
                  className="h-full bg-emerald-500 rounded-full"
                  style={{ width: `${dossier.sub_scores.score_education}%` }}
                />
              </div>
            </div>

            {/* Dimensi 4: Preferensi (Bobot 10%) */}
            <div className="p-3.5 rounded-xl border border-slate-800 bg-tig-surface/80 space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-purple-400 truncate">
                  4. Preferensi &amp; Gaji
                </span>
                <span className="text-[10px] font-mono px-1.5 py-0.2 rounded bg-purple-950 text-purple-300 border border-purple-800">
                  10%
                </span>
              </div>
              <div className="flex items-baseline justify-between font-mono">
                <span className="text-xl font-bold text-white tabular-nums">
                  {Math.round(dossier.sub_scores.score_preference)}
                </span>
                <span className="text-xs text-slate-500">
                  +{prefContrib} poin
                </span>
              </div>
              <div className="w-full h-1.5 bg-slate-800 rounded-full overflow-hidden">
                <div
                  className="h-full bg-purple-500 rounded-full"
                  style={{ width: `${dossier.sub_scores.score_preference}%` }}
                />
              </div>
            </div>
          </div>
        </div>

        {/* Dual Qualitative Comparison Grid: Strengths vs Gaps */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {/* Kelebihan (Strengths) */}
          <div className="p-4 rounded-xl border border-emerald-800/40 bg-emerald-950/20 space-y-3">
            <h4 className="text-xs font-bold uppercase tracking-wider text-emerald-300 flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4 text-emerald-400" />
              <span>Keunggulan &amp; Kekuatan Utama ({dossier.kelebihan.length})</span>
            </h4>
            <ul className="space-y-2 text-xs text-slate-200">
              {dossier.kelebihan.map((item, idx) => (
                <li key={idx} className="flex items-start gap-2">
                  <span className="text-emerald-400 font-bold mt-0.5">•</span>
                  <span className="leading-relaxed">{item}</span>
                </li>
              ))}
            </ul>
          </div>

          {/* Catatan Kesenjangan (Gaps / Weaknesses) */}
          <div className="p-4 rounded-xl border border-amber-800/40 bg-amber-950/20 space-y-3">
            <h4 className="text-xs font-bold uppercase tracking-wider text-amber-300 flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 text-amber-400" />
              <span>Catatan Kesenjangan / Kualifikasi ({dossier.kekurangan.length})</span>
            </h4>
            <ul className="space-y-2 text-xs text-slate-200">
              {dossier.kekurangan.map((item, idx) => (
                <li key={idx} className="flex items-start gap-2">
                  <span className="text-amber-400 font-bold mt-0.5">•</span>
                  <span className="leading-relaxed">{item}</span>
                </li>
              ))}
            </ul>
          </div>
        </div>

        {/* PROTECTED PII DRAWER / SECTION (ANTI-BIAS GATE) */}
        <div className="p-4 rounded-xl border border-tig-border bg-tig-surfaceElevated space-y-3">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div className="flex items-center gap-2.5">
              <div className="w-8 h-8 rounded-lg bg-slate-800 border border-slate-700 flex items-center justify-center text-slate-300">
                {isContactUnlocked ? (
                  <Unlock className="w-4 h-4 text-emerald-400" />
                ) : (
                  <Lock className="w-4 h-4 text-slate-400" />
                )}
              </div>
              <div>
                <h4 className="text-xs font-bold text-white flex items-center gap-1.5">
                  <span>Informasi Kontak Pribadi Pelamar</span>
                  <span className="text-[10px] font-mono px-1.5 py-0.2 rounded bg-slate-800 text-slate-400">
                    Akses Terisolasi HR
                  </span>
                </h4>
                <p className="text-[11px] text-slate-400">
                  Data dikarantina agar proses evaluasi AI murni objektif tanpa bias nama, gender, atau kontak.
                </p>
              </div>
            </div>

            <div>
              {isContactUnlocked ? (
                <button
                  type="button"
                  onClick={() => setIsContactUnlocked(false)}
                  className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-semibold border border-slate-700 transition-colors"
                >
                  Kunci Kembali
                </button>
              ) : (
                <button
                  type="button"
                  onClick={handleUnlockContact}
                  disabled={isLoadingContact}
                  className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg bg-sky-600 hover:bg-sky-500 text-white text-xs font-bold shadow-tactile transition-colors disabled:opacity-50"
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
            <p className="text-xs text-rose-400 pt-1">{contactError}</p>
          )}

          {/* Unlocked Contact Details */}
          {isContactUnlocked && contactData && (
            <div className="pt-3 border-t border-slate-800 grid grid-cols-1 md:grid-cols-3 gap-3 animate-in fade-in duration-150 text-xs font-mono">
              <div className="p-3 rounded-lg bg-tig-surfaceCard border border-slate-800">
                <span className="text-slate-400 text-[10px] block mb-1">
                  NAMA LENGKAP PELAMAR:
                </span>
                <span className="text-white font-bold font-sans text-sm block">
                  {contactData.full_name}
                </span>
                {contactData.gender && (
                  <span className="text-slate-400 text-[11px] block mt-0.5">
                    {contactData.gender} {contactData.birth_date ? `• ${contactData.birth_date}` : ''}
                  </span>
                )}
              </div>

              <div className="p-3 rounded-lg bg-tig-surfaceCard border border-slate-800 space-y-1.5">
                <span className="text-slate-400 text-[10px] block">
                  WHATSAPP / NO. TELEPON:
                </span>
                <div className="flex items-center justify-between">
                  <span className="text-sky-300 font-bold">
                    {contactData.phone_number}
                  </span>
                  <div className="flex items-center gap-1">
                    <button
                      type="button"
                      onClick={() => copyPhone(contactData.phone_number)}
                      className="p-1 rounded hover:bg-slate-800 text-slate-400 hover:text-white"
                      title="Salin Nomor"
                    >
                      {copiedPhone ? (
                        <Check className="w-3.5 h-3.5 text-emerald-400" />
                      ) : (
                        <Copy className="w-3.5 h-3.5" />
                      )}
                    </button>
                    {contactData.phone_number && (
                      <a
                        href={`https://wa.me/${contactData.phone_number.replace(/^0/, '62')}`}
                        target="_blank"
                        rel="noreferrer"
                        className="p-1 rounded hover:bg-slate-800 text-emerald-400 hover:text-emerald-300"
                        title="Chat WhatsApp"
                      >
                        <MessageCircle className="w-3.5 h-3.5" />
                      </a>
                    )}
                  </div>
                </div>
              </div>

              <div className="p-3 rounded-lg bg-tig-surfaceCard border border-slate-800 space-y-1.5">
                <span className="text-slate-400 text-[10px] block">
                  ALAMAT EMAIL:
                </span>
                <div className="flex items-center justify-between">
                  <span className="text-slate-200 truncate mr-2">
                    {contactData.email_address}
                  </span>
                  <div className="flex items-center gap-1">
                    <button
                      type="button"
                      onClick={() => copyEmail(contactData.email_address)}
                      className="p-1 rounded hover:bg-slate-800 text-slate-400 hover:text-white"
                      title="Salin Email"
                    >
                      {copiedEmail ? (
                        <Check className="w-3.5 h-3.5 text-emerald-400" />
                      ) : (
                        <Copy className="w-3.5 h-3.5" />
                      )}
                    </button>
                    <a
                      href={`mailto:${contactData.email_address}`}
                      className="p-1 rounded hover:bg-slate-800 text-sky-400 hover:text-sky-300"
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
        <div className="pt-2 flex items-center justify-between border-t border-tig-border">
          <div className="flex items-center gap-2 text-xs text-slate-400">
            <ShieldCheck className="w-4 h-4 text-emerald-400" />
            <span>Kandidat telah lolos verifikasi PII karantina</span>
          </div>

          <button
            type="button"
            onClick={onClose}
            className="px-5 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-semibold transition-colors"
          >
            Tutup Dossier
          </button>
        </div>
      </div>
    </div>
  );
};
