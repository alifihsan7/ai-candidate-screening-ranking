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

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between border-b border-[#D5DFD9] pb-3">
        <div>
          <h2 className="text-lg font-bold text-[#13221C] flex items-center gap-2">
            <UploadCloud className="w-5 h-5 text-[#1B4938]" />
            <span>Unggah CV</span>
          </h2>
          <p className="text-xs text-[#385145] mt-0.5">
            Isi CV kamu dipakai untuk mengisi formulir lamaran. Kamu tetap bisa memeriksa dan mengubah semua isian sebelum mengirim.
          </p>
        </div>

        <div className="flex items-center p-0.5 rounded-lg bg-[#EBF1EE] border border-[#D5DFD9] text-xs">
          <button
            type="button"
            onClick={() => setActiveTab('upload')}
            className={`px-3 py-1 rounded-md font-semibold transition-colors ${
              activeTab === 'upload'
                ? 'bg-[#1B4938] text-white shadow-tactile'
                : 'text-[#2D4439] hover:text-[#13221C]'
            }`}
          >
            Unggah PDF/Word
          </button>
          <button
            type="button"
            onClick={() => setActiveTab('paste')}
            className={`px-3 py-1 rounded-md font-semibold transition-colors ${
              activeTab === 'paste'
                ? 'bg-[#1B4938] text-white shadow-tactile'
                : 'text-[#2D4439] hover:text-[#13221C]'
            }`}
          >
            Tempel Teks CV
          </button>
        </div>
      </div>

      {errorMessage && (
        <div className="p-3 rounded-lg bg-[#FCEBEB] border border-[#F6C1C1] text-[#8C1819] text-xs flex items-center gap-2.5 shadow-tactile-sm">
          <AlertCircle className="w-4 h-4 flex-shrink-0 text-[#9E2A2B]" />
          <span>{errorMessage}</span>
        </div>
      )}

      {isProcessing ? (
        <div className="p-8 rounded-xl border border-[#BBE5CD] bg-[#FCFDFC] text-center space-y-4 shadow-tactile-lg">
          <div className="w-8 h-8 mx-auto border-2 border-[#1B4938]/20 border-t-[#1B4938] rounded-full animate-spin" />
          <div>
            <h4 className="text-sm font-bold text-[#13221C] mb-1">Membaca CV...</h4>
            <p className="text-xs text-[#385145]">{processStep}</p>
          </div>
          <div className="w-64 h-1.5 mx-auto rounded-full bg-[#EBF1EE] overflow-hidden">
            <div className="h-full bg-[#1B4938] rounded-full animate-[progress_1.5s_ease-in-out_infinite]" />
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
          onClick={() => fileInputRef.current?.click()}
          className={`p-8 rounded-xl border-2 border-dashed text-center cursor-pointer transition-all duration-150 flex flex-col items-center justify-center gap-3 ${
            isDragging
              ? 'border-[#1B4938] bg-[#EBF6EF] ring-4 ring-[#1B4938]/10'
              : 'border-[#D5DFD9] hover:border-[#1B4938] bg-[#FCFDFC] hover:bg-[#F5F8F6] shadow-tactile-sm'
          }`}
        >
          <input
            type="file"
            ref={fileInputRef}
            className="hidden"
            accept=".pdf,.docx"
            onChange={(e) => {
              if (e.target.files && e.target.files[0]) {
                handleFileProcess(e.target.files[0]);
              }
            }}
          />

          <div className="w-12 h-12 rounded-xl bg-[#EBF1EE] border border-[#D5DFD9] flex items-center justify-center text-[#1B4938] group-hover:scale-105 transition-transform">
            <FileUp className="w-6 h-6 text-[#1B4938]" />
          </div>

          <div>
            <p className="text-sm font-bold text-[#13221C]">
              Klik untuk memilih berkas CV, atau seret berkas ke sini
            </p>
            <p className="text-xs text-[#385145] mt-1">
              Format PDF (.pdf) atau Word (.docx)
            </p>
          </div>
        </div>
      ) : (
        <div className="p-4 rounded-xl border border-[#D5DFD9] bg-[#FCFDFC] space-y-3 shadow-tactile-sm">
          <label htmlFor="cv-text" className="block text-xs font-semibold text-[#13221C]">
            Tempel isi CV kamu
          </label>
          <textarea
            id="cv-text"
            rows={7}
            value={rawText}
            onChange={(e) => setRawText(e.target.value)}
            placeholder="Salin seluruh isi CV (pendidikan, pengalaman kerja, keahlian) lalu tempel di sini"
            className="w-full rounded-lg bg-[#FCFDFC] border border-[#D5DFD9] p-3 text-sm text-[#13221C] placeholder-[#768F83] focus:border-[#1B4938] focus:ring-1 focus:ring-[#1B4938] outline-none"
          />
          <div className="flex justify-end">
            <button
              type="button"
              onClick={() => handleTextExtract()}
              disabled={!rawText.trim()}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-[#1B4938] hover:bg-[#265B46] disabled:bg-[#EBF1EE] text-white text-xs font-semibold transition-colors shadow-tactile disabled:text-[#768F83] disabled:cursor-not-allowed"
            >
              <span>Isi Formulir dari Teks Ini</span>
            </button>
          </div>
        </div>
      )}

      <div className="flex justify-end">
        <button
          type="button"
          onClick={onSkipToManual}
          className="text-xs text-[#1B4938] hover:text-[#265B46] font-semibold flex items-center gap-1 hover:underline"
        >
          <span>Isi Formulir Manual Tanpa CV</span>
          <ArrowRight className="w-3 h-3" />
        </button>
      </div>
    </div>
  );
};
