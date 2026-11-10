import React from 'react';
import { ShieldCheck, UserCheck, BarChart3 } from 'lucide-react';

interface NavbarProps {
  activePortal: 'applicant' | 'hr';
  onSelectPortal: (portal: 'applicant' | 'hr') => void;
  dossierCount?: number;
}

export const Navbar: React.FC<NavbarProps> = ({
  activePortal,
  onSelectPortal,
  dossierCount = 0,
}) => {
  return (
    <header className="sticky top-0 z-40 w-full border-b border-tig-border bg-tig-surface/90 backdrop-blur-md transition-colors">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between h-16">
          {/* Brand & Specification Badge */}
          <div className="flex items-center gap-3.5">
            <div className="w-9 h-9 rounded-lg bg-sky-950/80 border border-sky-600/50 flex items-center justify-center text-sky-400 shadow-[0_0_12px_rgba(2,132,199,0.3)]">
              <ShieldCheck className="w-5 h-5 text-sky-400" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span className="font-bold tracking-tight text-white text-base">
                  CANDIDATE RANKING
                </span>
                <span className="hidden sm:inline-flex items-center px-2 py-0.5 rounded text-[10px] font-mono font-semibold bg-sky-500/10 text-sky-400 border border-sky-500/20">
                  CSR-ENGINE-2026
                </span>
              </div>
              <p className="text-[11px] text-slate-400 font-mono tracking-tight hidden md:block">
                Universal Candidate Screening &amp; Deterministic 4-Dimension Engine
              </p>
            </div>
          </div>

          {/* Portal Switcher Tabs */}
          <nav className="flex items-center p-1 rounded-xl bg-tig-surfaceElevated border border-tig-border shadow-inner">
            <button
              type="button"
              onClick={() => onSelectPortal('applicant')}
              className={`flex items-center gap-2 px-3.5 py-1.5 rounded-lg text-xs font-medium transition-all duration-150 ${
                activePortal === 'applicant'
                  ? 'bg-sky-600 text-white shadow-tactile font-semibold'
                  : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/50'
              }`}
            >
              <UserCheck className="w-3.5 h-3.5" />
              <span>Portal Pelamar</span>
              <span className="hidden sm:inline text-[10px] opacity-75 font-mono">
                (Form-First)
              </span>
            </button>

            <button
              type="button"
              onClick={() => onSelectPortal('hr')}
              className={`flex items-center gap-2 px-3.5 py-1.5 rounded-lg text-xs font-medium transition-all duration-150 ${
                activePortal === 'hr'
                  ? 'bg-sky-600 text-white shadow-tactile font-semibold'
                  : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/50'
              }`}
            >
              <BarChart3 className="w-3.5 h-3.5" />
              <span>Dashboard HR</span>
              {dossierCount > 0 && (
                <span className="px-1.5 py-0.2 rounded-full text-[10px] font-mono bg-sky-950 text-sky-300 border border-sky-700/60">
                  {dossierCount}
                </span>
              )}
            </button>
          </nav>

          {/* System Security / Anti-Bias Pill */}
          <div className="hidden lg:flex items-center gap-2.5 px-3 py-1.5 rounded-lg bg-emerald-950/40 border border-emerald-800/40 text-emerald-300 text-xs font-mono">
            <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
            <span>Anti-Bias PII Isolation: ACTIVE</span>
          </div>
        </div>
      </div>
    </header>
  );
};
