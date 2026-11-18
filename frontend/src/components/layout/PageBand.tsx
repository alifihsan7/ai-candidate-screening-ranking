import React from 'react';

export type BandTone = 'applicant' | 'recruiter';
export type GlowPreset = 'home' | 'right' | 'left' | 'top' | 'score';

interface PageBandProps {
  tone: BandTone;
  glow?: GlowPreset;
  header: React.ReactNode;
  /** Isi pita di bawah header (judul halaman, langkah, dll). */
  children?: React.ReactNode;
  /** Ruang bawah pita, tempat kartu putih menumpuk. */
  bottomSpace?: string;
  width?: 'normal' | 'wide';
}

/** Satu cahaya blur diam di halaman depan; halaman lain polos. */
const Glows: React.FC<{ preset: GlowPreset; tone: BandTone }> = ({ preset, tone }) => {
  if (preset !== 'home') return null;
  const blue = tone === 'applicant' ? '#2563EB' : '#1D4ED8';
  return <div className="glow" style={{ width: 520, height: 520, background: blue, opacity: 0.5, top: -160, left: -80 }} />;
};

export const PageBand: React.FC<PageBandProps> = ({
  tone,
  glow = 'right',
  header,
  children,
  bottomSpace = 'pb-24',
  width = 'normal',
}) => {
  const max = width === 'wide' ? 'max-w-[1280px]' : 'max-w-[1200px]';
  return (
    <section
      className={`band on-dark ${tone === 'applicant' ? 'band-applicant' : 'band-recruiter'}`}
    >
      <div aria-hidden="true">
        <Glows preset={glow} tone={tone} />
      </div>
      <div className={`relative ${max} mx-auto px-4 sm:px-6`}>{header}</div>
      {children && <div className={`relative ${max} mx-auto px-4 sm:px-6 ${bottomSpace}`}>{children}</div>}
    </section>
  );
};
