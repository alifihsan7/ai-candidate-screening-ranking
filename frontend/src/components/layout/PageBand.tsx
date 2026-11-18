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

/** Cahaya blur yang bergerak pelan; murni hiasan. */
const Glows: React.FC<{ preset: GlowPreset; tone: BandTone }> = ({ preset, tone }) => {
  const blue = tone === 'applicant' ? '#2563EB' : '#1D4ED8';
  switch (preset) {
    case 'home':
      return (
        <>
          <div className="glow" style={{ width: 520, height: 520, background: blue, opacity: 0.55, top: -160, left: -80 }} />
          <div className="glow glow-alt" style={{ width: 460, height: 460, background: '#0EA5E9', opacity: 0.35, top: 40, right: -120 }} />
        </>
      );
    case 'left':
      return <div className="glow" style={{ width: 480, height: 480, background: blue, opacity: 0.5, bottom: -160, left: -120 }} />;
    case 'top':
      return <div className="glow" style={{ width: 520, height: 520, background: blue, opacity: 0.45, top: -260, right: -40 }} />;
    case 'score':
      return <div className="glow" style={{ width: 520, height: 520, background: '#10B981', opacity: 0.25, top: -240, left: '20%' }} />;
    default:
      return <div className="glow" style={{ width: 420, height: 420, background: blue, opacity: 0.45, top: -200, right: 80 }} />;
  }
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
      className={`band on-dark ${tone === 'applicant' ? 'band-applicant band-dots' : 'band-recruiter band-grid'}`}
    >
      <div aria-hidden="true">
        <Glows preset={glow} tone={tone} />
      </div>
      <div className={`relative ${max} mx-auto px-4 sm:px-6`}>{header}</div>
      {children && <div className={`relative ${max} mx-auto px-4 sm:px-6 ${bottomSpace}`}>{children}</div>}
    </section>
  );
};
