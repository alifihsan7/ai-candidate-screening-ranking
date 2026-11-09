import type { VisualScoreBand, CampusTierLevel, RecruitmentStage } from '../types';

export const formatRupiah = (val: number): string => {
  if (isNaN(val) || val === null || val === undefined) return 'Rp 0';
  return new Intl.NumberFormat('id-ID', {
    style: 'currency',
    currency: 'IDR',
    maximumFractionDigits: 0,
  }).format(val);
};

export const parseRupiah = (str: string): number => {
  const digitsOnly = str.replace(/[^\d]/g, '');
  if (!digitsOnly) return 0;
  return parseInt(digitsOnly, 10);
};

export const formatDurationMonths = (months: number): string => {
  if (!months || months <= 0) return 'Fresh Graduate';
  const years = Math.floor(months / 12);
  const remainingMonths = months % 12;

  if (years === 0) return `${months} bulan`;
  if (remainingMonths === 0) return `${years} tahun (${months} bln)`;
  return `${years} thn ${remainingMonths} bln (${months} bln)`;
};

export const getVisualBandColor = (
  band: VisualScoreBand
): {
  bg: string;
  text: string;
  border: string;
  dot: string;
  glow: string;
} => {
  switch (band) {
    case 'Tinggi':
      return {
        bg: 'bg-emerald-950/60',
        text: 'text-emerald-300',
        border: 'border-emerald-700/60',
        dot: 'bg-emerald-400',
        glow: 'shadow-[0_0_12px_rgba(16,185,129,0.2)]',
      };
    case 'Sedang':
      return {
        bg: 'bg-amber-950/60',
        text: 'text-amber-300',
        border: 'border-amber-700/60',
        dot: 'bg-amber-400',
        glow: 'shadow-[0_0_12px_rgba(245,158,11,0.2)]',
      };
    case 'Rendah':
      return {
        bg: 'bg-slate-900/80',
        text: 'text-slate-400',
        border: 'border-slate-700/60',
        dot: 'bg-slate-500',
        glow: 'shadow-none',
      };
    default:
      return {
        bg: 'bg-slate-900/60',
        text: 'text-slate-400',
        border: 'border-slate-800',
        dot: 'bg-slate-600',
        glow: 'shadow-none',
      };
  }
};

export const getCampusTierMeta = (
  tier: CampusTierLevel
): { label: string; badgeClass: string; desc: string } => {
  switch (tier) {
    case 'TIER_1':
      return {
        label: 'Tier 1 (Top Target)',
        badgeClass: 'bg-sky-950/70 text-sky-300 border-sky-700/60',
        desc: 'Perguruan Tinggi Klaster Unggulan Nasional',
      };
    case 'TIER_2':
      return {
        label: 'Tier 2 (Mitra)',
        badgeClass: 'bg-slate-800 text-slate-300 border-slate-700',
        desc: 'Perguruan Tinggi Akreditasi Unggul',
      };
    case 'TIER_3':
      return {
        label: 'Tier 3 (Reguler)',
        badgeClass: 'bg-zinc-900 text-zinc-400 border-zinc-800',
        desc: 'Perguruan Tinggi Terakreditasi Baik Sekali',
      };
    case 'NEUTRALIZED':
      return {
        label: 'Netral (Non-Bias)',
        badgeClass: 'bg-emerald-950/40 text-emerald-300 border-emerald-800/40',
        desc: 'Lowongan ini menerapkan evaluasi bebas pembobotan kampus',
      };
    default:
      return {
        label: 'Unlisted',
        badgeClass: 'bg-slate-900 text-slate-400 border-slate-800',
        desc: 'Institusi di luar daftar tier utama',
      };
  }
};

export const getRecruitmentStageBadge = (
  stage: RecruitmentStage
): { label: string; badgeClass: string } => {
  switch (stage) {
    case 'Seleksi':
      return { label: 'Tahap 1: Seleksi Berkas', badgeClass: 'bg-sky-950/60 text-sky-300 border-sky-800/60' };
    case 'Asesmen':
      return { label: 'Tahap 2: Asesmen Kompetensi', badgeClass: 'bg-purple-950/60 text-purple-300 border-purple-800/60' };
    case 'Interview':
      return { label: 'Tahap 3: Wawancara Panel', badgeClass: 'bg-amber-950/60 text-amber-300 border-amber-800/60' };
    case 'SPK':
      return { label: 'Tahap 4: Penawaran Kontrak (SPK)', badgeClass: 'bg-emerald-950/60 text-emerald-300 border-emerald-800/60' };
    case 'Ditolak':
      return { label: 'Tidak Lolos Kualifikasi', badgeClass: 'bg-rose-950/60 text-rose-300 border-rose-800/60' };
    default:
      return { label: stage, badgeClass: 'bg-slate-900 text-slate-300 border-slate-800' };
  }
};
