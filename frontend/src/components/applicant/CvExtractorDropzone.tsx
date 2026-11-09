import React, { useState, useRef } from 'react';
import {
  UploadCloud,
  FileText,
  Sparkles,
  CheckCircle2,
  AlertCircle,
  FileUp,
  Cpu,
  ArrowRight,
} from 'lucide-react';
import { extractDraftFromFile, extractDraftFromText } from '../../services/api';
import type { CandidateDigitalForm } from '../../types';

interface CvExtractorDropzoneProps {
  vacancyId: string;
  onExtracted: (draftForm: CandidateDigitalForm) => void;
  onSkipToManual: () => void;
}

const PRESET_CVS = [
  {
    label: 'Backend Developer (Senior Golang)',
    source: 'UI / 30 bln / Golang + Docker',
    text: `Rizky Pratama, S.Kom.
rizky.pratama@example.com | 081388776655 | Jakarta Selatan
S1 Teknik Informatika - Universitas Indonesia (UI)
IPK: 3.82 | Lulus Tahun 2022
TOEFL ITP: 570

Pengalaman Kerja:
PT Solusi Cloud Nusantara (Backend Software Engineer, 30 bulan)
Mengembangkan arsitektur microservices performa tinggi menggunakan Golang, PostgreSQL, Redis, dan Docker containerization. Mengimplementasikan REST API dan clean architecture.

Keahlian:
Golang, Go, Python, PostgreSQL, Docker, Redis, REST API, Git, Microservices, Unit Testing.

Preferensi:
Ekspektasi gaji Rp 14.000.000 / bulan. Domisili Jakarta Selatan, siap relokasi / penempatan hybrid.`,
  },
  {
    label: 'Business Analyst (Enterprise BRD)',
    source: 'ITB / 36 bln / BPMN + SQL',
    text: `Dewi Kartika Sari, S.T.
dewi.kartika@example.com | 081299887744 | Bandung
S1 Sistem Informasi - Institut Teknologi Bandung (ITB)
IPK: 3.65 | Lulus Tahun 2021
TOEFL ITP: 550

Pengalaman Kerja:
PT Integrasi Sistem Terpadu (Business Analyst, 36 bulan)
Menyusun Business Requirement Document (BRD), pemodelan proses bisnis BPMN, skenario UAT, serta koordinasi sprint Agile/Scrum antara tim bisnis dan engineer.

Keahlian:
BPMN, BRD, UAT, Agile, Scrum, SQL, Product Requirement, Jira, SDLC, Flowchart.

Preferensi:
Ekspektasi gaji Rp 13.500.000 / bulan. Domisili Bandung, bersedia kerja WFO.`,
  },
  {
    label: 'Junior Data Analyst (Fresh Grad)',
    source: 'Undip / Fresh Grad / Python + Tableau',
    text: `Fajar Nugroho, S.Si.
fajar.nugroho@example.com | 085711223344 | Jakarta
S1 Sains Data - Universitas Diponegoro
IPK: 3.55 | Lulus Tahun 2024
TOEFL ITP: 510

Portofolio & Pengalaman:
Magang Data Analyst di PT Retail Cerdas (6 bulan)
Melakukan eksplorasi data penjualan menggunakan Python (Pandas, NumPy), query agregasi SQL, dan merancang dashboard interaktif di Tableau.

Keahlian:
Python, SQL, Tableau, Pandas, Excel, Data Visualization, Statistics, Exploratory Data Analysis.

Preferensi:
Ekspektasi gaji Rp 7.500.000 / bulan. Domisili Jakarta, siap hybrid/WFO.`,
  },
];

export const CvExtractorDropzone: React.FC<CvExtractorDropzoneProps> = ({
  vacancyId,
  onExtracted,
  onSkipToManual,
}) => {
  const [isDragging, setIsDragging] = useState(false);
  const [isProcessing, setIsProcessing] = useState(false);
  const [processStep, setProcessStep] = useState<string>('');
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<'upload' | 'paste'>('upload');
  const [rawText, setRawText] = useState('');
  const fileInputRef = useRef<HTMLInputElement>(null);

  const simulateProgressSteps = async () => {
    setProcessStep('1/4: Membaca struktur berkas dokumen CV...');
    await new Promise((r) => setTimeout(r, 220));
    setProcessStep('2/4: Mengurai blok teks, riwayat pendidikan & pengalaman...');
    await new Promise((r) => setTimeout(r, 250));
    setProcessStep('3/4: Ekstraksi entitas & isolasi PII anti-bias...');
    await new Promise((r) => setTimeout(r, 200));
    setProcessStep('4/4: Mempopulasikan draf formulir digital...');
  };

  const handleFileProcess = async (file: File) => {
    setIsProcessing(true);
    setErrorMessage(null);

    try {
      simulateProgressSteps();
      const res = await extractDraftFromFile(file, vacancyId);
      onExtracted(res.draft_form);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Gagal mengekstrak berkas CV.';
      setErrorMessage(msg);
    } finally {
      setIsProcessing(false);
      setProcessStep('');
    }
  };

  const handleTextExtract = async (textToExtract?: string) => {
    const content = textToExtract || rawText;
    if (!content.trim()) {
      setErrorMessage('Harap masukkan teks CV terlebih dahulu.');
      return;
    }

    setIsProcessing(true);
    setErrorMessage(null);

    try {
      simulateProgressSteps();
      const res = await extractDraftFromText(content, vacancyId);
      onExtracted(res.draft_form);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Gagal mengekstrak teks CV.';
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
      {/* Tab Switcher: Upload File vs Paste Text */}
      <div className="flex items-center justify-between border-b border-tig-border pb-3">
        <div>
          <h2 className="text-lg font-bold text-white flex items-center gap-2">
            <UploadCloud className="w-5 h-5 text-sky-400" />
            <span>Ekstraksi CV Dokumen ke Draf Digital</span>
          </h2>
          <p className="text-xs text-slate-400 mt-0.5">
            Sistem otomatis memetakan isi CV ke draf formulir. Anda dapat meninjau dan merevisi seluruh isian sebelum konfirmasi submit.
          </p>
        </div>

        <div className="flex items-center p-0.5 rounded-lg bg-tig-surfaceElevated border border-tig-border text-xs">
          <button
            type="button"
            onClick={() => setActiveTab('upload')}
            className={`px-3 py-1 rounded-md font-medium transition-colors ${
              activeTab === 'upload'
                ? 'bg-slate-800 text-white shadow-sm'
                : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            Upload PDF/Word
          </button>
          <button
            type="button"
            onClick={() => setActiveTab('paste')}
            className={`px-3 py-1 rounded-md font-medium transition-colors ${
              activeTab === 'paste'
                ? 'bg-slate-800 text-white shadow-sm'
                : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            Paste Teks Mentah
          </button>
        </div>
      </div>

      {/* Error alert */}
      {errorMessage && (
        <div className="p-3 rounded-lg bg-rose-950/40 border border-rose-800/60 text-rose-300 text-xs flex items-center gap-2.5">
          <AlertCircle className="w-4 h-4 flex-shrink-0 text-rose-400" />
          <span>{errorMessage}</span>
        </div>
      )}

      {/* Processing State Overlay / Card */}
      {isProcessing ? (
        <div className="p-8 rounded-xl border border-sky-500/50 bg-tig-surfaceCard text-center space-y-4 shadow-tactile-lg">
          <div className="w-12 h-12 mx-auto rounded-full bg-sky-500/10 border border-sky-500/30 flex items-center justify-center animate-pulse">
            <Cpu className="w-6 h-6 text-sky-400 animate-spin" />
          </div>
          <div>
            <h4 className="text-sm font-bold text-white mb-1">
              Engine Ekstraksi Sedang Memproses CV...
            </h4>
            <p className="text-xs font-mono text-sky-400">
              {processStep || 'Menganalisis dokumen terstruktur...'}
            </p>
          </div>
          <div className="w-64 h-1.5 mx-auto rounded-full bg-slate-800 overflow-hidden">
            <div className="h-full bg-sky-500 rounded-full animate-[progress_1.5s_ease-in-out_infinite]" />
          </div>
        </div>
      ) : activeTab === 'upload' ? (
        /* Dropzone Upload */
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
              ? 'border-sky-500 bg-sky-950/30 ring-4 ring-sky-500/10'
              : 'border-slate-700/80 hover:border-slate-500 bg-tig-surfaceCard/70 hover:bg-tig-surfaceCard'
          }`}
        >
          <input
            type="file"
            ref={fileInputRef}
            className="hidden"
            accept=".pdf,.docx,.doc"
            onChange={(e) => {
              if (e.target.files && e.target.files[0]) {
                handleFileProcess(e.target.files[0]);
              }
            }}
          />

          <div className="w-12 h-12 rounded-xl bg-slate-800 border border-slate-700 flex items-center justify-center text-slate-300 group-hover:scale-105 transition-transform">
            <FileUp className="w-6 h-6 text-sky-400" />
          </div>

          <div>
            <p className="text-sm font-semibold text-slate-100">
              Klik untuk pilih berkas CV atau drag &amp; drop ke sini
            </p>
            <p className="text-xs text-slate-400 mt-1">
              Mendukung format berkas <span className="font-mono text-sky-400">PDF (.pdf)</span> dan{' '}
              <span className="font-mono text-sky-400">Word (.docx)</span> hingga 10MB
            </p>
          </div>

          <div className="inline-flex items-center gap-2 text-xs text-slate-400 bg-tig-surface px-3 py-1 rounded-full border border-slate-800">
            <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
            <span>Format CV Anda langsung dikonversi menjadi draf digital terstruktur</span>
          </div>
        </div>
      ) : (
        /* Paste Raw Text */
        <div className="p-4 rounded-xl border border-slate-700 bg-tig-surfaceCard space-y-3">
          <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300">
            Tempelkan Teks CV Lengkap:
          </label>
          <textarea
            rows={7}
            value={rawText}
            onChange={(e) => setRawText(e.target.value)}
            placeholder="Salin teks dari berkas CV Anda (nama, email, riwayat pendidikan, pengalaman kerja, keahlian) dan tempelkan di sini..."
            className="w-full rounded-lg bg-tig-surfaceElevated border border-slate-700 p-3 text-sm text-slate-100 placeholder-slate-500 font-mono focus:border-sky-500 focus:ring-1 focus:ring-sky-500 outline-none"
          />
          <div className="flex justify-end">
            <button
              type="button"
              onClick={() => handleTextExtract()}
              disabled={!rawText.trim()}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-sky-600 hover:bg-sky-500 disabled:bg-slate-800 text-white text-xs font-semibold transition-colors shadow-tactile disabled:text-slate-500 disabled:cursor-not-allowed"
            >
              <Sparkles className="w-3.5 h-3.5" />
              <span>Ekstrak Teks ke Draf Formulir</span>
            </button>
          </div>
        </div>
      )}

      {/* Quick Test: 1-Click Sample CV Presets */}
      <div className="p-3.5 rounded-xl border border-slate-800 bg-tig-surfaceElevated/60 space-y-2">
        <div className="flex items-center justify-between">
          <span className="text-xs font-semibold text-slate-300 flex items-center gap-1.5">
            <Sparkles className="w-3.5 h-3.5 text-amber-400" />
            <span>Atau Muat Cepat Contoh CV Terverifikasi (1-Click Test):</span>
          </span>
          <button
            type="button"
            onClick={onSkipToManual}
            className="text-xs text-sky-400 hover:text-sky-300 flex items-center gap-1 hover:underline"
          >
            <span>Isi Formulir Manual Tanpa CV</span>
            <ArrowRight className="w-3 h-3" />
          </button>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-2">
          {PRESET_CVS.map((preset, idx) => (
            <button
              key={idx}
              type="button"
              onClick={() => {
                setRawText(preset.text);
                handleTextExtract(preset.text);
              }}
              className="p-2.5 rounded-lg border border-slate-700/80 bg-tig-surfaceCard hover:border-sky-500/50 hover:bg-slate-800/80 text-left transition-all duration-100 group"
            >
              <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-200 group-hover:text-sky-300">
                <FileText className="w-3.5 h-3.5 text-slate-400 group-hover:text-sky-400" />
                <span className="truncate">{preset.label}</span>
              </div>
              <span className="text-[11px] font-mono text-slate-400 block mt-1 truncate">
                {preset.source}
              </span>
            </button>
          ))}
        </div>
      </div>
    </div>
  );
};
