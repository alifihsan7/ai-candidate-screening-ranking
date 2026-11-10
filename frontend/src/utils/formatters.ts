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
        bg: 'bg-[#EBF6EF]',
        text: 'text-[#124B2E]',
        border: 'border-[#BBE5CD]',
        dot: 'bg-[#1B6C47]',
        glow: 'shadow-tactile-sm',
      };
    case 'Sedang':
      return {
        bg: 'bg-[#FEF6E8]',
        text: 'text-[#7A3E02]',
        border: 'border-[#F8D8A7]',
        dot: 'bg-[#8A4C05]',
        glow: 'shadow-tactile-sm',
      };
    case 'Rendah':
      return {
        bg: 'bg-[#FCEBEB]',
        text: 'text-[#8C1819]',
        border: 'border-[#F6C1C1]',
        dot: 'bg-[#9E2A2B]',
        glow: 'shadow-tactile-sm',
      };
    default:
      return {
        bg: 'bg-[#EBF1EE]',
        text: 'text-[#2D4439]',
        border: 'border-[#D5DFD9]',
        dot: 'bg-[#40564D]',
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
        badgeClass: 'bg-[#E6F4EA] text-[#0E432B] border-[#A5D6B6]',
        desc: 'Perguruan Tinggi Klaster Unggulan Nasional',
      };
    case 'TIER_2':
      return {
        label: 'Tier 2 (Mitra)',
        badgeClass: 'bg-[#EBF1EE] text-[#2D4439] border-[#D5DFD9]',
        desc: 'Perguruan Tinggi Akreditasi Unggul',
      };
    case 'TIER_3':
      return {
        label: 'Tier 3 (Reguler)',
        badgeClass: 'bg-[#F5F8F6] text-[#385145] border-[#E2E9E5]',
        desc: 'Perguruan Tinggi Terakreditasi Baik Sekali',
      };
    case 'NEUTRALIZED':
      return {
        label: 'Netral (Non-Bias)',
        badgeClass: 'bg-[#EBF6EF] text-[#124B2E] border-[#BBE5CD]',
        desc: 'Lowongan ini menerapkan evaluasi bebas pembobotan kampus',
      };
    default:
      return {
        label: 'Unlisted',
        badgeClass: 'bg-[#F5F8F6] text-[#385145] border-[#D5DFD9]',
        desc: 'Institusi di luar daftar tier utama',
      };
  }
};

export const getRecruitmentStageBadge = (
  stage: RecruitmentStage
): { label: string; badgeClass: string } => {
  switch (stage) {
    case 'Seleksi':
      return { label: 'Tahap 1: Seleksi Berkas', badgeClass: 'bg-[#EBF6EF] text-[#124B2E] border-[#BBE5CD]' };
    case 'Asesmen':
      return { label: 'Tahap 2: Asesmen Kompetensi', badgeClass: 'bg-[#FEF6E8] text-[#7A3E02] border-[#F8D8A7]' };
    case 'Interview':
      return { label: 'Tahap 3: Wawancara Panel', badgeClass: 'bg-[#E6F4EA] text-[#0E432B] border-[#A5D6B6]' };
    case 'SPK':
      return { label: 'Tahap 4: Penawaran Kontrak (SPK)', badgeClass: 'bg-[#EBF6EF] text-[#124B2E] border-[#BBE5CD]' };
    case 'Ditolak':
      return { label: 'Tidak Lolos Kualifikasi', badgeClass: 'bg-[#FCEBEB] text-[#8C1819] border-[#F6C1C1]' };
    default:
      return { label: stage, badgeClass: 'bg-[#EBF1EE] text-[#2D4439] border-[#D5DFD9]' };
  }
};
