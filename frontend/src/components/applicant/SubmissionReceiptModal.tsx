import React from 'react';
import {
  CheckCircle2,
  ShieldCheck,
  Copy,
  Check,
  ArrowRight,
} from 'lucide-react';
import type { CandidateScoreDossier } from '../../types';

interface SubmissionReceiptModalProps {
  dossier: CandidateScoreDossier;
  onClose: () => void;
  onGoToHrDashboard: () => void;
}

export const SubmissionReceiptModal: React.FC<SubmissionReceiptModalProps> = ({
  dossier,
  onClose,
  onGoToHrDashboard,
}) => {
  const [copied, setCopied] = React.useState(false);
  const [submissionTime] = React.useState(() =>
    new Date().toLocaleString('id-ID', {
      dateStyle: 'medium',
      timeStyle: 'short',
    })
  );

  const copyAppId = () => {
    navigator.clipboard.writeText(dossier.application_id);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm animate-in fade-in duration-150">
      <div className="relative w-full max-w-lg rounded-2xl border border-emerald-600/40 bg-tig-surfaceCard p-6 shadow-tactile-lg text-slate-100 space-y-5">
        {/* Header Icon */}
        <div className="flex items-center gap-3.5">
          <div className="w-12 h-12 rounded-xl bg-emerald-950/80 border border-emerald-600/60 flex items-center justify-center text-emerald-400 shadow-[0_0_15px_rgba(16,185,129,0.25)] flex-shrink-0">
            <CheckCircle2 className="w-7 h-7" />
          </div>
          <div>
            <span className="text-[11px] font-mono uppercase tracking-wider text-emerald-400 font-semibold">
              Tanda Terima Pendaftaran Resmi
            </span>
            <h3 className="text-xl font-bold text-white">
              Lamaran Berhasil Didaftarkan
            </h3>
          </div>
        </div>

        {/* Receipt Details Box */}
        <div className="p-4 rounded-xl border border-slate-700 bg-tig-surfaceElevated space-y-3 font-mono text-xs">
          <div className="flex items-center justify-between pb-2 border-b border-slate-800">
            <span className="text-slate-400">Nomor Registrasi:</span>
            <div className="flex items-center gap-2">
              <span className="font-bold text-sky-400 text-sm">
                {dossier.application_id}
              </span>
              <button
                type="button"
                onClick={copyAppId}
                className="p-1 rounded hover:bg-slate-800 text-slate-400 hover:text-white transition-colors"
                title="Salin Nomor Registrasi"
              >
                {copied ? (
                  <Check className="w-3.5 h-3.5 text-emerald-400" />
                ) : (
                  <Copy className="w-3.5 h-3.5" />
                )}
              </button>
            </div>
          </div>

          <div className="flex items-center justify-between pb-2 border-b border-slate-800">
            <span className="text-slate-400">Formasi / Posisi:</span>
            <span className="text-slate-200 font-sans font-medium text-right">
              {dossier.vacancy_id}
            </span>
          </div>

          <div className="flex items-center justify-between pb-2 border-b border-slate-800">
            <span className="text-slate-400">Status Tahap:</span>
            <span className="px-2.5 py-0.5 rounded-full font-sans text-[11px] font-semibold bg-sky-950 text-sky-300 border border-sky-700">
              {dossier.evaluation_stage || 'Seleksi'}
            </span>
          </div>

          <div className="flex items-center justify-between">
            <span className="text-slate-400">Waktu Terdaftar:</span>
            <span className="text-slate-300">
              {submissionTime}
            </span>
          </div>
        </div>

        {/* PII Isolation Affirmation */}
        <div className="p-3.5 rounded-xl border border-slate-800 bg-tig-surface/80 flex items-start gap-3 text-xs">
          <ShieldCheck className="w-4 h-4 text-emerald-400 flex-shrink-0 mt-0.5" />
          <p className="text-slate-300 leading-relaxed">
            Data kontak dan identitas diri Anda telah diamankan ke brankas karantina PII. Proses evaluasi AI dan ranking leaderboard HR dijalankan secara terisolasi 100% bebas bias.
          </p>
        </div>

        {/* Actions */}
        <div className="pt-2 flex flex-col sm:flex-row items-center justify-end gap-2.5">
          <button
            type="button"
            onClick={onClose}
            className="w-full sm:w-auto px-4 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-semibold transition-colors"
          >
            Tutup
          </button>
          <button
            type="button"
            onClick={onGoToHrDashboard}
            className="w-full sm:w-auto inline-flex items-center justify-center gap-2 px-5 py-2.5 rounded-lg bg-sky-600 hover:bg-sky-500 text-white text-xs font-bold transition-all shadow-tactile hover:shadow-glow-primary"
          >
            <span>Buka Dashboard Leaderboard HR</span>
            <ArrowRight className="w-4 h-4" />
          </button>
        </div>
      </div>
    </div>
  );
};
