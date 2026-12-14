import React from 'react';
import { LogOut } from 'lucide-react';
import type { ApplicantUser, AuthUser } from '../../types';

export type Portal = 'home' | 'applicant' | 'hr' | 'admin' | 'candidate' | 'review';

interface NavbarProps {
  activePortal: Portal;
  onSelectPortal: (portal: Portal) => void;
  dossierCount?: number;
  hrUser?: AuthUser | null;
  onLogout?: () => void;
  applicantUser?: ApplicantUser | null;
  onApplicantLogout?: () => void;
  applicantView?: 'apply' | 'mine';
  onChangeApplicantView?: (view: 'apply' | 'mine') => void;
}

const SUBTITLE: Record<Portal, string> = {
  home: 'Lamaran kerja dan penilaian kandidat',
  applicant: 'Portal Pelamar',
  hr: 'Portal Recruiter',
  admin: 'Portal Recruiter',
  candidate: 'Portal Recruiter',
  review: 'Portal Recruiter',
};

function initials(name: string): string {
  const parts = name.trim().split(/\s+/).filter(Boolean);
  const letters = (parts[0]?.[0] ?? '') + (parts.length > 1 ? parts[parts.length - 1][0] : '');
  return letters.toUpperCase() || '?';
}

/** Logo dan nama; dipakai di semua pita header. */
export const Brand: React.FC<{ subtitle?: string; onClick: () => void; label?: string; tone?: 'applicant' | 'recruiter' }> = ({
  subtitle,
  onClick,
  label = 'Ke halaman depan',
  tone = 'applicant',
}) => (
  <button
    type="button"
    onClick={onClick}
    aria-label={label}
    className="flex items-center gap-2.5 text-left text-white rounded-xl min-h-[44px]"
  >
    <span
      aria-hidden="true"
      className={`w-9 h-9 rounded-[10px] bg-white flex items-center justify-center font-display font-extrabold text-base ${
        tone === 'applicant' ? 'text-[#0B1B3F]' : 'text-[#0B1220]'
      }`}
    >
      T
    </span>
    <span className="flex flex-col">
      <span className="font-display font-bold text-base leading-tight">Rekrutmen TIG</span>
      {subtitle && (
        <span className={`text-[13px] ${tone === 'applicant' ? 'text-blue-200' : 'text-slate-400'}`}>{subtitle}</span>
      )}
    </span>
  </button>
);

/**
 * Header di dalam pita gelap. Portal pelamar dan portal Recruiter terpisah: masing-masing hanya
 * menampilkan menunya sendiri. Pintu masuk ke keduanya hanya ada di halaman depan.
 */
export const Navbar: React.FC<NavbarProps> = ({
  activePortal,
  onSelectPortal,
  dossierCount = 0,
  hrUser = null,
  onLogout,
  applicantUser = null,
  onApplicantLogout,
  applicantView,
  onChangeApplicantView,
}) => {
  const inRecruiter = activePortal === 'hr' || activePortal === 'admin' || activePortal === 'candidate' || activePortal === 'review';
  const tone = inRecruiter ? 'recruiter' : 'applicant';

  const account = (name: string, onClick?: () => void) => (
    <div className="flex items-center gap-3">
      <span
        aria-hidden="true"
        className={`w-9 h-9 rounded-full flex items-center justify-center text-sm font-semibold text-white ${
          inRecruiter ? 'bg-slate-700' : 'bg-blue-500'
        }`}
      >
        {initials(name)}
      </span>
      <span className="hidden md:inline text-[15px] text-slate-200">{name}</span>
      <button type="button" onClick={onClick} className="btn btn-ghost-dark btn-sm !min-h-[40px] !px-3.5">
        <LogOut aria-hidden="true" className="w-4 h-4" />
        <span>Keluar</span>
      </button>
    </div>
  );

  return (
    <header className="flex flex-wrap items-center justify-between gap-x-6 gap-y-3 py-4">
      <Brand
        subtitle={SUBTITLE[activePortal]}
        onClick={() => onSelectPortal(inRecruiter ? 'hr' : activePortal === 'applicant' ? 'applicant' : 'home')}
        label={inRecruiter ? 'Ke Daftar Kandidat' : activePortal === 'applicant' ? 'Ke halaman pelamar' : 'Ke halaman depan'}
        tone={tone}
      />

      {inRecruiter && hrUser && (
        <nav aria-label="Menu Recruiter" className="seg-nav order-last md:order-none w-full md:w-auto">
          <button
            type="button"
            onClick={() => onSelectPortal('hr')}
            aria-current={activePortal === 'hr' || activePortal === 'candidate' ? 'page' : undefined}
            className="flex-1 md:flex-none"
          >
            <span>Daftar Kandidat</span>
            {dossierCount > 0 && (
              <span className="px-2 rounded-full text-[13px] tabular-nums font-bold bg-blue-500/20 text-inherit">
                {dossierCount}
              </span>
            )}
          </button>
          <button
            type="button"
            onClick={() => onSelectPortal('admin')}
            aria-current={activePortal === 'admin' ? 'page' : undefined}
            className="flex-1 md:flex-none"
          >
            Kelola Lowongan
          </button>
          <button
            type="button"
            onClick={() => onSelectPortal('review')}
            aria-current={activePortal === 'review' ? 'page' : undefined}
            className="flex-1 md:flex-none"
          >
            Penilaian HR
          </button>
        </nav>
      )}

      {activePortal === 'applicant' && applicantUser && applicantView && onChangeApplicantView && (
        <div role="tablist" aria-label="Menu pelamar" className="seg-nav order-last md:order-none w-full md:w-auto">
          <button
            type="button"
            role="tab"
            aria-selected={applicantView === 'apply'}
            onClick={() => onChangeApplicantView('apply')}
            className="flex-1 md:flex-none"
          >
            Lamar Kerja
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={applicantView === 'mine'}
            onClick={() => onChangeApplicantView('mine')}
            className="flex-1 md:flex-none"
          >
            Lamaran Saya
          </button>
        </div>
      )}

      {inRecruiter && hrUser
        ? account(hrUser.display_name, onLogout)
        : activePortal === 'applicant' && applicantUser
          ? account(applicantUser.display_name, onApplicantLogout)
          : null}
    </header>
  );
};
