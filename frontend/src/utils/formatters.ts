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
        bg: 'bg-[#ECFDF5]',
        text: 'text-[#047857]',
        border: 'border-[#A7F3D0]',
        dot: 'bg-[#047857]',
        glow: 'shadow-tactile-sm',
      };
    case 'Sedang':
      return {
        bg: 'bg-[#FFFBEB]',
        text: 'text-[#B45309]',
        border: 'border-[#FDE68A]',
        dot: 'bg-[#B45309]',
        glow: 'shadow-tactile-sm',
      };
    case 'Rendah':
      return {
        bg: 'bg-[#FEF2F2]',
        text: 'text-[#B91C1C]',
        border: 'border-[#FECACA]',
        dot: 'bg-[#DC2626]',
        glow: 'shadow-tactile-sm',
      };
    default:
      return {
        bg: 'bg-[#F1F5F9]',
        text: 'text-[#334155]',
        border: 'border-[#E2E8F0]',
        dot: 'bg-[#475569]',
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
        badgeClass: 'bg-[#F5F3FF] text-[#5B21B6] border-[#DDD6FE]',
        desc: 'Kampus ada di daftar Tier 1 lowongan ini',
      };
    case 'TIER_2':
      return {
        label: 'Tier 2',
        badgeClass: 'bg-[#F1F5F9] text-[#334155] border-[#E2E8F0]',
        desc: 'Kampus ada di daftar Tier 2 lowongan ini',
      };
    case 'TIER_3':
      return {
        label: 'Tier 3',
        badgeClass: 'bg-[#F8FAFC] text-[#475569] border-[#F1F5F9]',
        desc: 'Kampus ada di daftar Tier 3 lowongan ini',
      };
    case 'NEUTRALIZED':
      return {
        label: 'Tidak dinilai',
        badgeClass: 'bg-[#ECFDF5] text-[#047857] border-[#A7F3D0]',
        desc: 'Lowongan ini tidak memakai tier kampus',
      };
    default:
      return {
        label: 'Di luar daftar',
        badgeClass: 'bg-[#F8FAFC] text-[#475569] border-[#E2E8F0]',
        desc: 'Kampus tidak ada di daftar tier lowongan ini',
      };
  }
};

export const getRecruitmentStageBadge = (
  stage: RecruitmentStage
): { label: string; badgeClass: string } => {
  switch (stage) {
    case 'Seleksi':
      return { label: 'Seleksi', badgeClass: 'bg-[#EFF6FF] text-[#1D4ED8] border-[#BFDBFE]' };
    case 'Asesmen':
      return { label: 'Asesmen', badgeClass: 'bg-[#FFFBEB] text-[#B45309] border-[#FDE68A]' };
    case 'Interview':
      return { label: 'Interview', badgeClass: 'bg-[#F5F3FF] text-[#5B21B6] border-[#DDD6FE]' };
    case 'SPK':
      return { label: 'SPK', badgeClass: 'bg-[#ECFDF5] text-[#047857] border-[#A7F3D0]' };
    case 'Ditolak':
      return { label: 'Ditolak', badgeClass: 'bg-[#FEF2F2] text-[#B91C1C] border-[#FECACA]' };
    default:
      return { label: stage, badgeClass: 'bg-[#F1F5F9] text-[#334155] border-[#E2E8F0]' };
  }
};

/** Warna kategori skor: hijau ≥ 80, kuning 50–79, merah < 50 (sama dengan batas kategori). */
export const scoreColor = (score: number): string =>
  score >= 80 ? '#10B981' : score >= 50 ? '#F59E0B' : '#EF4444';
