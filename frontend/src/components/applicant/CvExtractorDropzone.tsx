import React, { useState, useRef } from 'react';
import { UploadCloud, AlertCircle, FileUp, ArrowRight } from 'lucide-react';
import { ApiError, extractDraftFromFile, extractDraftFromText } from '../../services/api';
import type { CandidateDigitalForm } from '../../types';

interface CvExtractorDropzoneProps {
  vacancyId: string;
  onExtracted: (draftForm: CandidateDigitalForm) => void;
  onSkipToManual: () => void;
  onSessionExpired: () => void;
}


export const CvExtractorDropzone: React.FC<CvExtractorDropzoneProps> = ({
  vacancyId,
  onExtracted,
  onSkipToManual,
  onSessionExpired,
}) => {
  const [isDragging, setIsDragging] = useState(false);
  const [isProcessing, setIsProcessing] = useState(false);
  const [processStep, setProcessStep] = useState<string>('');
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<'upload' | 'paste'>('upload');
  const [rawText, setRawText] = useState('');
  const fileInputRef = useRef<HTMLInputElement>(null);

  const showProgressNote = () => {
    setProcessStep('Membaca CV dan mengisi formulir. Biasanya 10–30 detik, jangan tutup halaman ini.');
  };

  const handleFileProcess = async (file: File) => {
    setIsProcessing(true);
    setErrorMessage(null);

    try {
      showProgressNote();
      const res = await extractDraftFromFile(file, vacancyId);
      onExtracted(res.draft_form);
    } catch (err: unknown) {
      if (err instanceof ApiError && err.status === 401) return onSessionExpired();
      const msg = err instanceof Error ? err.message : 'CV gagal dibaca. Coba lagi, atau isi formulir secara manual.';
      setErrorMessage(msg);
    } finally {
      setIsProcessing(false);
      setProcessStep('');
    }
  };

  const handleTextExtract = async (textToExtract?: string) => {
    const content = textToExtract || rawText;
    if (!content.trim()) {
      setErrorMessage('Tempel isi CV terlebih dahulu.');
      return;
    }

    setIsProcessing(true);
    setErrorMessage(null);

    try {
      showProgressNote();
      const res = await extractDraftFromText(content, vacancyId);
      onExtracted(res.draft_form);
    } catch (err: unknown) {
      if (err instanceof ApiError && err.status === 401) return onSessionExpired();
      const msg = err instanceof Error ? err.message : 'Teks CV gagal dibaca. Coba lagi, atau isi formulir secara manual.';
      setErrorMessage(msg);
    } finally {
      setIsProcessing(false);
      setProcessStep('');
    }
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);

    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      const file = e.dataTransfer.files[0];
      handleFileProcess(file);
    }
  };

  const tabClass = (on: boolean) =>
    `min-h-[40px] px-4 rounded-[9px] text-[15px] transition-colors ${
      on ? 'bg-white shadow-tactile-sm font-semibold text-slate-900' : 'font-medium text-slate-600 hover:text-slate-900'
    }`;

  return (
    <div className="rv d3 card card-raised p-5 sm:p-7 flex flex-col gap-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <p className="m-0 max-w-[560px] text-[15px] leading-relaxed text-slate-600">
          Isi CV kamu dipakai untuk mengisi formulir lamaran. Kamu tetap bisa memeriksa dan mengubah semua isian sebelum mengirim.
        </p>
        <div className="flex gap-1 p-1 rounded-xl bg-slate-200/70">
          <button type="button" onClick={() => setActiveTab('upload')} aria-pressed={activeTab === 'upload'} className={tabClass(activeTab === 'upload')}>
            Unggah PDF/Word
          </button>
          <button type="button" onClick={() => setActiveTab('paste')} aria-pressed={activeTab === 'paste'} className={tabClass(activeTab === 'paste')}>
            Tempel Teks CV
          </button>
        </div>
      </div>

      {errorMessage && (
        <div role="alert" className="p-3.5 rounded-xl bg-red-50 border border-red-200 text-red-700 text-[15px] flex items-center gap-2.5">
          <AlertCircle aria-hidden="true" className="w-5 h-5 flex-shrink-0" />
          <span>{errorMessage}</span>
        </div>
      )}

      {isProcessing ? (
        <div role="status" className="p-8 rounded-2xl border border-blue-100 bg-blue-50/40 text-center flex flex-col items-center gap-4">
          <div className="w-10 h-10 border-[3px] border-accent/20 border-t-accent rounded-full animate-spin" aria-hidden="true" />
          <div>
            <h4 className="m-0 mb-1 text-lg font-bold text-slate-900">Membaca CV...</h4>
            <p className="m-0 text-[15px] text-slate-600">{processStep}</p>
          </div>
          <div aria-hidden="true" className="w-full max-w-[256px] h-1.5 rounded-full bg-slate-200 overflow-hidden">
            <div className="indeterminate h-full w-2/5 bg-accent rounded-full" />
          </div>
        </div>
      ) : activeTab === 'upload' ? (
        <div
          onDragOver={(e) => {
            e.preventDefault();
            setIsDragging(true);
          }}
          onDragLeave={() => setIsDragging(false)}
          onDrop={handleDrop}
          className={`relative px-5 py-10 sm:p-12 rounded-2xl border-2 border-dashed text-center transition-all duration-200 has-[:focus-visible]:outline has-[:focus-visible]:outline-[3px] has-[:focus-visible]:outline-offset-2 has-[:focus-visible]:outline-accent flex flex-col items-center justify-center gap-4 ${
            isDragging
              ? 'border-accent bg-blue-50 ring-4 ring-accent/10 scale-[1.01]'
              : 'border-slate-300 bg-slate-50 hover:border-accent hover:bg-blue-50/50'
          }`}
        >
          <input
            id="cv-file"
            type="file"
            ref={fileInputRef}
            className="sr-only"
            accept=".pdf,.docx"
            onChange={(e) => {
              if (e.target.files && e.target.files[0]) {
                handleFileProcess(e.target.files[0]);
              }
            }}
          />
          <span className="float-y w-16 h-16 rounded-2xl bg-accent text-white flex items-center justify-center shadow-[0_10px_24px_-8px_rgba(37,99,235,.6)]">
            <FileUp aria-hidden="true" className="w-7 h-7" />
          </span>
          <div>
            <label htmlFor="cv-file" className="block text-[17px] font-semibold text-slate-900 cursor-pointer after:absolute after:inset-0 after:rounded-2xl">
              Klik untuk memilih berkas CV, atau seret berkas ke sini
            </label>
            <p className="m-0 mt-1.5 text-[15px] text-slate-600">Format PDF (.pdf) atau Word (.docx)</p>
          </div>
        </div>
      ) : (
        <div className="flex flex-col gap-3">
          <label htmlFor="cv-text" className="field-label !mb-0">
            Tempel isi CV kamu
          </label>
          <textarea
            id="cv-text"
            rows={8}
            value={rawText}
            onChange={(e) => setRawText(e.target.value)}
            placeholder="Salin seluruh isi CV (pendidikan, pengalaman kerja, keahlian) lalu tempel di sini"
            className="field"
          />
          <div className="flex justify-end">
            <button type="button" onClick={() => handleTextExtract()} disabled={!rawText.trim()} className="btn btn-primary">
              <UploadCloud aria-hidden="true" className="w-[18px] h-[18px]" />
              <span>Isi Formulir dari Teks Ini</span>
            </button>
          </div>
        </div>
      )}

      <div className="flex justify-end border-t border-slate-100 pt-4">
        <button type="button" onClick={onSkipToManual} className="btn btn-secondary btn-sm">
          <span>Isi Formulir Manual Tanpa CV</span>
          <ArrowRight aria-hidden="true" className="arr w-4 h-4" />
        </button>
      </div>
    </div>
  );
};
