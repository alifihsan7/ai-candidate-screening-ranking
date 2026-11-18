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

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="receipt-title"
      className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60"
    >
      <div className="relative w-full max-w-lg rounded-2xl border border-[#BBE5CD] bg-[#FCFDFC] p-6 shadow-tactile-lg text-[#13221C] space-y-5">
        <div className="flex items-center gap-3.5">
          <div className="w-12 h-12 rounded-xl bg-[#EBF6EF] border border-[#BBE5CD] flex items-center justify-center flex-shrink-0">
            <CheckCircle2 className="w-7 h-7 text-[#1B6C47]" />
          </div>
          <div>
            <span className="text-xs text-[#1B6C47] font-semibold">Tanda terima lamaran</span>
            <h3 id="receipt-title" className="text-xl font-bold text-[#13221C]">
              Lamaran Berhasil Dikirim
            </h3>
          </div>
        </div>

        <div className="p-4 rounded-xl border border-[#D5DFD9] bg-[#F5F8F6] space-y-3 text-xs">
          <div className="flex items-center justify-between pb-2 border-b border-[#E2E9E5]">
            <span className="text-[#385145]">Nomor lamaran</span>
            <div className="flex items-center gap-2">
              <span className="font-mono font-bold text-[#1B4938] text-sm">{receipt.application_id}</span>
              <button
                type="button"
                onClick={copyAppId}
                className="p-1 rounded hover:bg-[#EBF1EE] text-[#385145] hover:text-[#13221C] transition-colors"
                aria-label="Salin nomor lamaran"
                title="Salin nomor lamaran"
              >
                {copied ? <Check className="w-3.5 h-3.5 text-[#1B6C47]" /> : <Copy className="w-3.5 h-3.5" />}
              </button>
            </div>
          </div>

          <div className="flex items-center justify-between pb-2 border-b border-[#E2E9E5]">
            <span className="text-[#385145]">Posisi</span>
            <span className="text-[#13221C] font-semibold text-right">{positionTitle}</span>
          </div>

          <div className="flex items-center justify-between pb-2 border-b border-[#E2E9E5]">
            <span className="text-[#385145]">Status</span>
            <span className="px-2.5 py-0.5 rounded-full text-[11px] font-semibold bg-[#EBF6EF] text-[#124B2E] border border-[#BBE5CD]">
              {receipt.evaluation_stage || 'Seleksi'}
            </span>
          </div>

          <div className="flex items-center justify-between">
            <span className="text-[#385145]">Waktu kirim</span>
            <span className="text-[#2D4439] font-medium">{submissionTime}</span>
          </div>
        </div>

        <div className="p-3.5 rounded-xl border border-[#BBE5CD] bg-[#EBF6EF] flex items-start gap-3 text-xs">
          <ShieldCheck className="w-4 h-4 text-[#1B6C47] flex-shrink-0 mt-0.5" />
          <p className="text-[#124B2E] leading-relaxed">
            Simpan nomor lamaran ini. Nama dan kontak kamu disimpan terpisah dan tidak dipakai dalam penilaian.
            Recruiter akan menghubungi kamu bila lamaran berlanjut.
          </p>
        </div>

        <div className="pt-2 flex justify-end">
          <button
            type="button"
            onClick={onClose}
            className="w-full sm:w-auto px-5 py-2.5 rounded-lg bg-[#1B4938] hover:bg-[#265B46] text-white text-xs font-bold transition-colors"
          >
            Selesai
          </button>
        </div>
      </div>
    </div>
  );
};
