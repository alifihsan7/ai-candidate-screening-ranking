import React from 'react';

interface ApplicantAccountBarProps {
  view: 'apply' | 'mine';
  signedIn: boolean;
  onChangeView: (view: 'apply' | 'mine' | 'auth') => void;
}

export const ApplicantAccountBar: React.FC<ApplicantAccountBarProps> = ({ view, signedIn, onChangeView }) => {
  const tab = (active: boolean) =>
    `px-3.5 py-1.5 rounded-lg text-xs font-semibold ${active ? 'bg-[#1B4938] text-white' : 'text-[#2D4439]'}`;

  return (
    <div className="flex flex-wrap items-center justify-between gap-2">
      <div role="tablist" aria-label="Menu pelamar" className="inline-flex p-1 rounded-xl bg-[#EBF1EE] border border-[#D5DFD9]">
        <button type="button" role="tab" aria-selected={view === 'apply'} onClick={() => onChangeView('apply')} className={tab(view === 'apply')}>
          Lamar Kerja
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={view === 'mine'}
          onClick={() => onChangeView(signedIn ? 'mine' : 'auth')}
          className={tab(view === 'mine')}
        >
          Lamaran Saya
        </button>
      </div>
      {!signedIn && (
        <button
          type="button"
          onClick={() => onChangeView('auth')}
          className="text-xs font-semibold text-[#1B4938] underline"
        >
          Masuk atau daftar untuk memantau lamaran
        </button>
      )}
    </div>
  );
};
