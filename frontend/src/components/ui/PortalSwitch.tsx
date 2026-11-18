import React from 'react';

interface PortalSwitchProps {
  active: 'applicant' | 'hr';
  onSelect: (portal: 'applicant' | 'hr') => void;
}

const OPTIONS = [
  { id: 'applicant' as const, label: 'Pelamar' },
  { id: 'hr' as const, label: 'Recruiter' },
];

/** Pilihan masuk sebagai Pelamar atau Recruiter, di atas formulir login. */
export const PortalSwitch: React.FC<PortalSwitchProps> = ({ active, onSelect }) => (
  <nav aria-label="Masuk sebagai" className="inline-flex self-start p-1 rounded-xl bg-slate-100 border border-slate-200">
    {OPTIONS.map(({ id, label }) => {
      const current = id === active;
      return (
        <button
          key={id}
          type="button"
          aria-current={current ? 'page' : undefined}
          onClick={() => !current && onSelect(id)}
          className={`min-h-[40px] px-5 rounded-lg text-[15px] font-semibold transition-colors ${
            current ? 'bg-white text-slate-900 shadow-sm' : 'text-slate-600 hover:text-slate-900'
          }`}
        >
          {label}
        </button>
      );
    })}
  </nav>
);
