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
      <div className="flex items-center justify-between border-b border-[#D5DFD9] pb-3">
        <div>
          <h2 className="text-lg font-bold text-[#13221C] flex items-center gap-2">
            <UploadCloud className="w-5 h-5 text-[#1B4938]" />
            <span>Ekstraksi CV Dokumen ke Draf Digital</span>
          </h2>
          <p className="text-xs text-[#385145] mt-0.5">
            Sistem otomatis memetakan isi CV ke draf formulir. Anda dapat meninjau dan merevisi seluruh isian sebelum konfirmasi submit.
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
            Upload PDF/Word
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
            Paste Teks Mentah
          </button>
        </div>
      </div>

      {/* Error alert */}
      {errorMessage && (
        <div className="p-3 rounded-lg bg-[#FCEBEB] border border-[#F6C1C1] text-[#8C1819] text-xs flex items-center gap-2.5 shadow-tactile-sm">
          <AlertCircle className="w-4 h-4 flex-shrink-0 text-[#9E2A2B]" />
          <span>{errorMessage}</span>
        </div>
      )}

      {/* Processing State Overlay / Card */}
      {isProcessing ? (
        <div className="p-8 rounded-xl border border-[#BBE5CD] bg-[#FCFDFC] text-center space-y-4 shadow-tactile-lg">
          <div className="w-12 h-12 mx-auto rounded-full bg-[#EBF6EF] border border-[#BBE5CD] flex items-center justify-center animate-pulse">
            <Cpu className="w-6 h-6 text-[#1B4938] animate-spin" />
          </div>
          <div>
            <h4 className="text-sm font-bold text-[#13221C] mb-1">
              Engine Ekstraksi Sedang Memproses CV...
            </h4>
            <p className="text-xs font-mono text-[#1B6C47]">
              {processStep || 'Menganalisis dokumen terstruktur...'}
            </p>
          </div>
          <div className="w-64 h-1.5 mx-auto rounded-full bg-[#EBF1EE] overflow-hidden">
            <div className="h-full bg-[#1B4938] rounded-full animate-[progress_1.5s_ease-in-out_infinite]" />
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
              ? 'border-[#1B4938] bg-[#EBF6EF] ring-4 ring-[#1B4938]/10'
              : 'border-[#D5DFD9] hover:border-[#1B4938] bg-[#FCFDFC] hover:bg-[#F5F8F6] shadow-tactile-sm'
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

          <div className="w-12 h-12 rounded-xl bg-[#EBF1EE] border border-[#D5DFD9] flex items-center justify-center text-[#1B4938] group-hover:scale-105 transition-transform">
            <FileUp className="w-6 h-6 text-[#1B4938]" />
          </div>

          <div>
            <p className="text-sm font-bold text-[#13221C]">
              Klik untuk pilih berkas CV atau drag &amp; drop ke sini
            </p>
            <p className="text-xs text-[#385145] mt-1">
              Mendukung format berkas <span className="font-mono text-[#1B4938] font-semibold">PDF (.pdf)</span> dan{' '}
              <span className="font-mono text-[#1B4938] font-semibold">Word (.docx)</span> hingga 10MB
            </p>
          </div>

          <div className="inline-flex items-center gap-2 text-xs text-[#124B2E] bg-[#EBF6EF] px-3 py-1 rounded-full border border-[#BBE5CD]">
            <CheckCircle2 className="w-3.5 h-3.5 text-[#1B6C47]" />
            <span>Format CV Anda langsung dikonversi menjadi draf digital terstruktur</span>
          </div>
        </div>
      ) : (
        /* Paste Raw Text */
        <div className="p-4 rounded-xl border border-[#D5DFD9] bg-[#FCFDFC] space-y-3 shadow-tactile-sm">
          <label className="block text-xs font-semibold uppercase tracking-wider text-[#13221C]">
            Tempelkan Teks CV Lengkap:
          </label>
          <textarea
            rows={7}
            value={rawText}
            onChange={(e) => setRawText(e.target.value)}
            placeholder="Salin teks dari berkas CV Anda (nama, email, riwayat pendidikan, pengalaman kerja, keahlian) dan tempelkan di sini..."
            className="w-full rounded-lg bg-[#FCFDFC] border border-[#D5DFD9] p-3 text-sm text-[#13221C] placeholder-[#768F83] font-mono focus:border-[#1B4938] focus:ring-1 focus:ring-[#1B4938] outline-none"
          />
          <div className="flex justify-end">
            <button
              type="button"
              onClick={() => handleTextExtract()}
              disabled={!rawText.trim()}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-[#1B4938] hover:bg-[#265B46] disabled:bg-[#EBF1EE] text-white text-xs font-semibold transition-colors shadow-tactile disabled:text-[#768F83] disabled:cursor-not-allowed"
            >
              <Sparkles className="w-3.5 h-3.5" />
              <span>Ekstrak Teks ke Draf Formulir</span>
            </button>
          </div>
        </div>
      )}

      {/* Quick Test: 1-Click Sample CV Presets */}
      <div className="p-3.5 rounded-xl border border-[#D5DFD9] bg-[#EBF1EE] space-y-2 shadow-tactile-sm">
        <div className="flex items-center justify-between">
          <span className="text-xs font-semibold text-[#13221C] flex items-center gap-1.5">
            <Sparkles className="w-3.5 h-3.5 text-[#8A4C05]" />
            <span>Atau Muat Cepat Contoh CV Terverifikasi (1-Click Test):</span>
          </span>
          <button
            type="button"
            onClick={onSkipToManual}
            className="text-xs text-[#1B4938] hover:text-[#265B46] font-semibold flex items-center gap-1 hover:underline"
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
              className="p-2.5 rounded-lg border border-[#D5DFD9] bg-[#FCFDFC] hover:border-[#1B4938] hover:bg-[#F5F8F6] text-left transition-all duration-100 group shadow-tactile-sm"
            >
              <div className="flex items-center gap-1.5 text-xs font-bold text-[#13221C] group-hover:text-[#1B4938]">
                <FileText className="w-3.5 h-3.5 text-[#2D4439] group-hover:text-[#1B4938]" />
                <span className="truncate">{preset.label}</span>
              </div>
              <span className="text-[11px] font-mono text-[#385145] block mt-1 truncate">
                {preset.source}
              </span>
            </button>
          ))}
        </div>
      </div>
    </div>
  );
};
