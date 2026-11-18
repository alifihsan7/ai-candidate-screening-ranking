import React from 'react';
import { CheckCircle2, ShieldCheck, Copy, Check } from 'lucide-react';
import type { SubmissionReceipt } from '../../types';

interface SubmissionReceiptModalProps {
  receipt: SubmissionReceipt;
  positionTitle: string;
  onClose: () => void;
}

export const SubmissionReceiptModal: React.FC<SubmissionReceiptModalProps> = ({
  receipt,
  positionTitle,
  onClose,
}) => {
  const [copied, setCopied] = React.useState(false);
  const [submissionTime] = React.useState(() =>
    new Date().toLocaleString('id-ID', {
      dateStyle: 'medium',
      timeStyle: 'short',
    })
  );

  const copyAppId = () => {
    navigator.clipboard.writeText(receipt.application_id);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const row = 'flex flex-wrap items-center justify-between gap-x-4 gap-y-1 py-3 border-b border-slate-100 last:border-0';

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="receipt-title"
      className="dialog-backdrop fixed inset-0 z-50 flex items-end sm:items-center justify-center p-3 sm:p-4 bg-slate-950/60 backdrop-blur-sm overflow-y-auto"
    >
      <div className="dialog-panel relative w-full max-w-lg rounded-[20px] bg-white shadow-tactile-lg text-slate-900 overflow-hidden">
        <div className="band band-applicant band-dots px-6 pt-6 pb-10">
          <div aria-hidden="true">
            <div className="glow" style={{ width: 320, height: 320, background: '#10B981', opacity: 0.35, top: -180, right: -60 }} />
          </div>
          <div className="flex items-center gap-4">
            <span className="pop w-14 h-14 rounded-2xl bg-emerald-500 flex items-center justify-center flex-shrink-0 shadow-[0_10px_24px_-8px_rgba(16,185,129,.7)]">
              <CheckCircle2 aria-hidden="true" className="w-8 h-8 text-white" />
            </span>
            <div>
              <span className="text-sm text-emerald-300 font-semibold">Tanda terima lamaran</span>
              <h3 id="receipt-title" className="m-0 font-display text-2xl font-bold text-white">
                Lamaran Berhasil Dikirim
              </h3>
            </div>
          </div>
        </div>

        <div className="relative -mt-6 mx-4 sm:mx-6 px-5 py-1 rounded-2xl border border-slate-200 bg-white shadow-card text-[15px]">
          <div className={row}>
            <span className="text-slate-600">Nomor lamaran</span>
            <div className="flex items-center gap-1">
              <span className="font-mono font-bold text-accent">{receipt.application_id}</span>
              <button
                type="button"
                onClick={copyAppId}
                className="w-10 h-10 rounded-lg flex items-center justify-center hover:bg-slate-100 text-slate-600 hover:text-slate-900 transition-colors"
                aria-label="Salin nomor lamaran"
                title="Salin nomor lamaran"
              >
                {copied ? <Check aria-hidden="true" className="w-4 h-4 text-emerald-700" /> : <Copy aria-hidden="true" className="w-4 h-4" />}
              </button>
            </div>
          </div>
          <div className={row}>
            <span className="text-slate-600">Posisi</span>
            <span className="text-slate-900 font-semibold text-right">{positionTitle}</span>
          </div>
          <div className={row}>
            <span className="text-slate-600">Status</span>
            <span className="px-3 py-1 rounded-full text-[13px] font-semibold bg-blue-50 text-blue-700">
              {receipt.evaluation_stage || 'Seleksi'}
            </span>
          </div>
          <div className={row}>
            <span className="text-slate-600">Waktu kirim</span>
            <span className="text-slate-700 font-medium">{submissionTime}</span>
          </div>
        </div>

        <div className="mx-4 sm:mx-6 mt-4 p-4 rounded-2xl bg-emerald-50 flex items-start gap-3 text-[15px]">
          <ShieldCheck aria-hidden="true" className="w-5 h-5 text-emerald-700 flex-shrink-0 mt-0.5" />
          <p className="m-0 text-emerald-900 leading-relaxed">
            Simpan nomor lamaran ini. Nama dan kontak kamu disimpan terpisah dan tidak dipakai dalam penilaian.
            Recruiter akan menghubungi kamu bila lamaran berlanjut.
          </p>
        </div>

        <div className="p-4 sm:p-6 flex justify-end">
          <button type="button" onClick={onClose} autoFocus className="btn btn-primary w-full sm:w-auto">
            Selesai
          </button>
        </div>
      </div>
    </div>
  );
};
