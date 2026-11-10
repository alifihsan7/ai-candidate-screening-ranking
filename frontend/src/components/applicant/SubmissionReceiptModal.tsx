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
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm animate-in fade-in duration-150">
      <div className="relative w-full max-w-lg rounded-2xl border border-[#BBE5CD] bg-[#FCFDFC] p-6 shadow-tactile-lg text-[#13221C] space-y-5">
        {/* Header Icon */}
        <div className="flex items-center gap-3.5">
          <div className="w-12 h-12 rounded-xl bg-[#EBF6EF] border border-[#BBE5CD] flex items-center justify-center text-[#1B6C47] shadow-tactile flex-shrink-0">
            <CheckCircle2 className="w-7 h-7 text-[#1B6C47]" />
          </div>
          <div>
            <span className="text-[11px] font-mono uppercase tracking-wider text-[#1B6C47] font-semibold">
              Tanda Terima Pendaftaran Resmi
            </span>
            <h3 className="text-xl font-bold text-[#13221C]">
              Lamaran Berhasil Didaftarkan
            </h3>
          </div>
        </div>

        {/* Receipt Details Box */}
        <div className="p-4 rounded-xl border border-[#D5DFD9] bg-[#F5F8F6] space-y-3 font-mono text-xs">
          <div className="flex items-center justify-between pb-2 border-b border-[#E2E9E5]">
            <span className="text-[#385145]">Nomor Registrasi:</span>
            <div className="flex items-center gap-2">
              <span className="font-bold text-[#1B4938] text-sm">
                {dossier.application_id}
              </span>
              <button
                type="button"
                onClick={copyAppId}
                className="p-1 rounded hover:bg-[#EBF1EE] text-[#385145] hover:text-[#13221C] transition-colors"
                title="Salin Nomor Registrasi"
              >
                {copied ? (
                  <Check className="w-3.5 h-3.5 text-[#1B6C47]" />
                ) : (
                  <Copy className="w-3.5 h-3.5" />
                )}
              </button>
            </div>
          </div>

          <div className="flex items-center justify-between pb-2 border-b border-[#E2E9E5]">
            <span className="text-[#385145]">Formasi / Posisi:</span>
            <span className="text-[#13221C] font-sans font-semibold text-right">
              {dossier.vacancy_id}
            </span>
          </div>

          <div className="flex items-center justify-between pb-2 border-b border-[#E2E9E5]">
            <span className="text-[#385145]">Status Tahap:</span>
            <span className="px-2.5 py-0.5 rounded-full font-sans text-[11px] font-semibold bg-[#EBF6EF] text-[#124B2E] border border-[#BBE5CD]">
              {dossier.evaluation_stage || 'Seleksi'}
            </span>
          </div>

          <div className="flex items-center justify-between">
            <span className="text-[#385145]">Waktu Terdaftar:</span>
            <span className="text-[#2D4439] font-medium">
              {submissionTime}
            </span>
          </div>
        </div>

        {/* PII Isolation Affirmation */}
        <div className="p-3.5 rounded-xl border border-[#BBE5CD] bg-[#EBF6EF] flex items-start gap-3 text-xs">
          <ShieldCheck className="w-4 h-4 text-[#1B6C47] flex-shrink-0 mt-0.5" />
          <p className="text-[#124B2E] leading-relaxed">
            Data kontak dan identitas diri Anda telah diamankan ke brankas karantina PII. Proses evaluasi AI dan ranking leaderboard HR dijalankan secara terisolasi 100% bebas bias.
          </p>
        </div>

        {/* Actions */}
        <div className="pt-2 flex flex-col sm:flex-row items-center justify-end gap-2.5">
          <button
            type="button"
            onClick={onClose}
            className="w-full sm:w-auto px-4 py-2 rounded-lg bg-[#EBF1EE] hover:bg-[#D5DFD9] text-[#2D4439] hover:text-[#13221C] border border-[#D5DFD9] text-xs font-semibold transition-colors"
          >
            Tutup
          </button>
          <button
            type="button"
            onClick={onGoToHrDashboard}
            className="w-full sm:w-auto inline-flex items-center justify-center gap-2 px-5 py-2.5 rounded-lg bg-[#1B4938] hover:bg-[#265B46] text-white text-xs font-bold transition-all shadow-tactile hover:shadow-glow-primary"
          >
            <span>Buka Dashboard Leaderboard HR</span>
            <ArrowRight className="w-4 h-4" />
          </button>
        </div>
      </div>
    </div>
  );
};
