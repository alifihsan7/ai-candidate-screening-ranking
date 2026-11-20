import React, { useEffect, useRef } from 'react';
import { X } from 'lucide-react';
import { ApplicationFormPanel } from './ApplicationFormPanel';

interface ApplicationFormDialogProps {
  applicationId: string;
  mode?: 'recruiter' | 'applicant';
  onClose: () => void;
}

const FOCUSABLE = 'a[href], button:not([disabled]), input, select, textarea, [tabindex]:not([tabindex="-1"])';

/** Formulir lamaran dalam pop up: Escape atau klik latar menutup, fokus kembali ke tombol pembuka. */
export const ApplicationFormDialog: React.FC<ApplicationFormDialogProps> = ({ applicationId, mode = 'recruiter', onClose }) => {
  const panelRef = useRef<HTMLDivElement>(null);
  const closeRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    const opener = document.activeElement as HTMLElement | null;
    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    closeRef.current?.focus();
    return () => {
      document.body.style.overflow = previousOverflow;
      opener?.focus();
    };
  }, []);

  // Di level dokumen: fokus bisa lepas saat tombol di dalam pop up diganti elemen lain
  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        onClose();
        return;
      }
      const panel = panelRef.current;
      if (e.key !== 'Tab' || !panel) return;
      const items = Array.from(panel.querySelectorAll<HTMLElement>(FOCUSABLE));
      if (items.length === 0) return;
      const first = items[0];
      const last = items[items.length - 1];
      const inside = panel.contains(document.activeElement);
      if (!inside || (e.shiftKey && document.activeElement === first)) {
        e.preventDefault();
        (e.shiftKey ? last : first).focus();
      } else if (!e.shiftKey && document.activeElement === last) {
        e.preventDefault();
        first.focus();
      }
    };
    document.addEventListener('keydown', onKeyDown);
    return () => document.removeEventListener('keydown', onKeyDown);
  }, [onClose]);

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="formulir-judul"
      onMouseDown={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
      className="dialog-backdrop fixed inset-0 z-50 flex items-end sm:items-center justify-center p-3 sm:p-6 bg-slate-950/60 backdrop-blur-sm"
    >
      <div
        ref={panelRef}
        className="dialog-panel w-full max-w-3xl max-h-[92vh] flex flex-col rounded-[20px] bg-white shadow-tactile-lg text-slate-900 overflow-hidden"
      >
        <div className="flex items-center justify-between gap-4 px-5 sm:px-7 py-4 border-b border-slate-200">
          <h2 id="formulir-judul" className="m-0 font-display text-xl font-bold">
            Formulir lamaran
          </h2>
          <button
            ref={closeRef}
            type="button"
            onClick={onClose}
            aria-label="Tutup formulir"
            className="w-10 h-10 rounded-lg flex items-center justify-center text-slate-600 hover:text-slate-900 hover:bg-slate-100"
          >
            <X aria-hidden="true" className="w-5 h-5" />
          </button>
        </div>
        <div className="overflow-y-auto px-5 sm:px-7 py-5 sm:py-6">
          <ApplicationFormPanel applicationId={applicationId} mode={mode} />
        </div>
      </div>
    </div>
  );
};
