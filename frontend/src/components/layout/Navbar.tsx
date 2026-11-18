import React from 'react';
import { ShieldCheck, BarChart3, LogOut, Settings } from 'lucide-react';
import type { ApplicantUser, AuthUser } from '../../types';

export type Portal = 'home' | 'applicant' | 'hr' | 'admin';

interface NavbarProps {
  activePortal: Portal;
  onSelectPortal: (portal: Portal) => void;
  dossierCount?: number;
  hrUser?: AuthUser | null;
  onLogout?: () => void;
  applicantUser?: ApplicantUser | null;
  onApplicantLogout?: () => void;
}

const SUBTITLE: Record<Portal, string> = {
  home: 'Lamaran kerja dan penilaian kandidat',
  applicant: 'Portal Pelamar',
  hr: 'Portal Recruiter',
  admin: 'Portal Recruiter',
};

/**
 * Portal pelamar dan portal Recruiter terpisah: masing-masing hanya menampilkan menunya sendiri.
 * Pintu masuk ke keduanya hanya ada di halaman depan.
 */
export const Navbar: React.FC<NavbarProps> = ({
  activePortal,
  onSelectPortal,
  dossierCount = 0,
  hrUser = null,
  onLogout,
  applicantUser = null,
  onApplicantLogout,
}) => {
  const inRecruiter = activePortal === 'hr' || activePortal === 'admin';
  const tab = (active: boolean) =>
    `flex flex-1 sm:flex-none justify-center items-center gap-2 px-3.5 py-1.5 rounded-lg text-xs font-semibold transition-all duration-150 ${
      active ? 'bg-[#1B4938] text-white shadow-tactile' : 'text-[#2D4439] hover:text-[#13221C] hover:bg-[#D5DFD9]/40'
    }`;
  const account = (name: string, onClick?: () => void) => (
    <div className="flex items-center gap-2 text-xs text-[#2D4439]">
      <span className="hidden md:inline">{name}</span>
      <button
        type="button"
        onClick={onClick}
        className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-[#D5DFD9] bg-[#FCFDFC] hover:bg-[#EBF1EE] font-semibold"
      >
        <LogOut className="w-3.5 h-3.5" />
        <span>Keluar</span>
      </button>
    </div>
  );

  return (
    <header className="sticky top-0 z-40 w-full border-b border-[#D5DFD9] bg-[#FCFDFC]">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex flex-wrap sm:flex-nowrap items-center justify-between gap-x-3 gap-y-2 py-2 min-h-14">
          <button
            type="button"
            onClick={() => onSelectPortal('home')}
            aria-label="Ke halaman depan"
            className="flex items-center gap-3 text-left"
          >
            <div className="w-8 h-8 rounded-lg bg-[#EBF6EF] border border-[#BBE5CD] flex items-center justify-center text-[#1B4938] shadow-tactile-sm">
              <ShieldCheck className="w-5 h-5 text-[#1B4938]" />
            </div>
            <div>
              <span className="block font-bold tracking-tight text-[#13221C] text-sm">Rekrutmen TIG</span>
              <span className="block text-[11px] text-[#385145]">{SUBTITLE[activePortal]}</span>
            </div>
          </button>

          {inRecruiter && hrUser && (
            <nav aria-label="Menu Recruiter" className="order-last sm:order-none w-full sm:w-auto flex items-center p-1 rounded-xl bg-[#EBF1EE] border border-[#D5DFD9] shadow-inner">
              <button
                type="button"
                onClick={() => onSelectPortal('hr')}
                aria-current={activePortal === 'hr' ? 'page' : undefined}
                className={tab(activePortal === 'hr')}
              >
                <BarChart3 className="w-3.5 h-3.5" />
                <span>Daftar Kandidat</span>
                {dossierCount > 0 && (
                  <span className="px-1.5 rounded-full text-[11px] font-mono bg-[#EBF6EF] text-[#124B2E] border border-[#BBE5CD] font-bold">
                    {dossierCount}
                  </span>
                )}
              </button>
              <button
                type="button"
                onClick={() => onSelectPortal('admin')}
                aria-current={activePortal === 'admin' ? 'page' : undefined}
                className={tab(activePortal === 'admin')}
              >
                <Settings className="w-3.5 h-3.5" />
                <span>Kelola Lowongan</span>
              </button>
            </nav>
          )}

          {inRecruiter && hrUser
            ? account(hrUser.display_name, onLogout)
            : activePortal === 'applicant' && applicantUser
              ? account(applicantUser.display_name, onApplicantLogout)
              : null}
        </div>
      </div>
    </header>
  );
};
