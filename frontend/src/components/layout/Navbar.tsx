import React from 'react';
import { ShieldCheck, UserCheck, BarChart3, LogOut, Settings } from 'lucide-react';
import type { ApplicantUser, AuthUser } from '../../types';

interface NavbarProps {
  activePortal: 'home' | 'applicant' | 'hr' | 'admin';
  onSelectPortal: (portal: 'home' | 'applicant' | 'hr' | 'admin') => void;
  dossierCount?: number;
  hrUser?: AuthUser | null;
  onLogout?: () => void;
  applicantUser?: ApplicantUser | null;
  onApplicantLogout?: () => void;
}

export const Navbar: React.FC<NavbarProps> = ({
  activePortal,
  onSelectPortal,
  dossierCount = 0,
  hrUser = null,
  onLogout,
  applicantUser = null,
  onApplicantLogout,
}) => {
  return (
    <header className="sticky top-0 z-40 w-full border-b border-[#D5DFD9] bg-[#FCFDFC]">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between h-14">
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
              <div className="flex items-center gap-2">
                <span className="font-bold tracking-tight text-[#13221C] text-sm">
                  Rekrutmen TIG
                </span>
              </div>
              <p className="text-[11px] text-[#385145] hidden md:block">
                Lamaran kerja dan penilaian kandidat
              </p>
            </div>
          </button>

          <nav className="flex items-center p-1 rounded-xl bg-[#EBF1EE] border border-[#D5DFD9] shadow-inner">
            <button
              type="button"
              onClick={() => onSelectPortal('applicant')}
              className={`flex items-center gap-2 px-3.5 py-1.5 rounded-lg text-xs font-semibold transition-all duration-150 ${
                activePortal === 'applicant'
                  ? 'bg-[#1B4938] text-white shadow-tactile'
                  : 'text-[#2D4439] hover:text-[#13221C] hover:bg-[#D5DFD9]/40'
              }`}
            >
              <UserCheck className="w-3.5 h-3.5" />
              <span>Lamar Kerja</span>
            </button>

            <button
              type="button"
              onClick={() => onSelectPortal('hr')}
              className={`flex items-center gap-2 px-3.5 py-1.5 rounded-lg text-xs font-semibold transition-all duration-150 ${
                activePortal === 'hr'
                  ? 'bg-[#1B4938] text-white shadow-tactile'
                  : 'text-[#2D4439] hover:text-[#13221C] hover:bg-[#D5DFD9]/40'
              }`}
            >
              <BarChart3 className="w-3.5 h-3.5" />
              <span>Halaman HR</span>
              {dossierCount > 0 && (
                <span className="px-1.5 py-0.2 rounded-full text-[11px] font-mono bg-[#EBF6EF] text-[#124B2E] border border-[#BBE5CD] font-bold">
                  {dossierCount}
                </span>
              )}
            </button>

            {hrUser && (
              <button
                type="button"
                onClick={() => onSelectPortal('admin')}
                className={`flex items-center gap-2 px-3.5 py-1.5 rounded-lg text-xs font-semibold transition-all duration-150 ${
                  activePortal === 'admin'
                    ? 'bg-[#1B4938] text-white shadow-tactile'
                    : 'text-[#2D4439] hover:text-[#13221C] hover:bg-[#D5DFD9]/40'
                }`}
              >
                <Settings className="w-3.5 h-3.5" />
                <span>{hrUser.role === 'admin' ? 'Kelola Lowongan' : 'Lowongan'}</span>
              </button>
            )}
          </nav>

          {hrUser ? (
            <div className="flex items-center gap-2 text-xs text-[#2D4439]">
              <span className="hidden md:inline">
                {hrUser.display_name}{' '}
                <span className="text-[#385145]">({hrUser.role === 'admin' ? 'Admin' : 'HR'})</span>
              </span>
              <button
                type="button"
                onClick={onLogout}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-[#D5DFD9] bg-[#FCFDFC] hover:bg-[#EBF1EE] font-semibold"
              >
                <LogOut className="w-3.5 h-3.5" />
                <span>Keluar</span>
              </button>
            </div>
          ) : applicantUser && activePortal === 'applicant' ? (
            <div className="flex items-center gap-2 text-xs text-[#2D4439]">
              <span className="hidden md:inline">{applicantUser.display_name}</span>
              <button
                type="button"
                onClick={onApplicantLogout}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-[#D5DFD9] bg-[#FCFDFC] hover:bg-[#EBF1EE] font-semibold"
              >
                <LogOut className="w-3.5 h-3.5" />
                <span>Keluar</span>
              </button>
            </div>
          ) : null}
        </div>
      </div>
    </header>
  );
};
