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
  if (!months || months <= 0) return 'Tanpa syarat pengalaman';
  const years = Math.floor(months / 12);
  const remainingMonths = months % 12;

  if (years === 0) return `Pengalaman ${months} bulan`;
  if (remainingMonths === 0) return `Pengalaman ${years} tahun`;
  return `Pengalaman ${years} tahun ${remainingMonths} bulan`;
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
        label: 'Tier 1',
        badgeClass: 'bg-[#E6F4EA] text-[#0E432B] border-[#A5D6B6]',
        desc: 'Kampus ada di daftar Tier 1 lowongan ini',
      };
    case 'TIER_2':
      return {
        label: 'Tier 2',
        badgeClass: 'bg-[#EBF1EE] text-[#2D4439] border-[#D5DFD9]',
        desc: 'Kampus ada di daftar Tier 2 lowongan ini',
      };
    case 'TIER_3':
      return {
        label: 'Tier 3',
        badgeClass: 'bg-[#F5F8F6] text-[#385145] border-[#E2E9E5]',
        desc: 'Kampus ada di daftar Tier 3 lowongan ini',
      };
    case 'NEUTRALIZED':
      return {
        label: 'Tidak dinilai',
        badgeClass: 'bg-[#EBF6EF] text-[#124B2E] border-[#BBE5CD]',
        desc: 'Lowongan ini tidak memakai tier kampus',
      };
    default:
      return {
        label: 'Di luar daftar',
        badgeClass: 'bg-[#F5F8F6] text-[#385145] border-[#D5DFD9]',
        desc: 'Kampus tidak ada di daftar tier lowongan ini',
      };
  }
};

export const getRecruitmentStageBadge = (
  stage: RecruitmentStage
): { label: string; badgeClass: string } => {
  switch (stage) {
    case 'Seleksi':
      return { label: 'Seleksi', badgeClass: 'bg-[#EBF6EF] text-[#124B2E] border-[#BBE5CD]' };
    case 'Asesmen':
      return { label: 'Asesmen', badgeClass: 'bg-[#FEF6E8] text-[#7A3E02] border-[#F8D8A7]' };
    case 'Interview':
      return { label: 'Interview', badgeClass: 'bg-[#E6F4EA] text-[#0E432B] border-[#A5D6B6]' };
    case 'SPK':
      return { label: 'SPK', badgeClass: 'bg-[#EBF6EF] text-[#124B2E] border-[#BBE5CD]' };
    case 'Ditolak':
      return { label: 'Ditolak', badgeClass: 'bg-[#FCEBEB] text-[#8C1819] border-[#F6C1C1]' };
    default:
      return { label: stage, badgeClass: 'bg-[#EBF1EE] text-[#2D4439] border-[#D5DFD9]' };
  }
};
