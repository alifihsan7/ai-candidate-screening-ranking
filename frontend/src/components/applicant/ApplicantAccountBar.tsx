import React from 'react';

interface ApplicantAccountBarProps {
  view: 'apply' | 'mine';
  onChangeView: (view: 'apply' | 'mine') => void;
}

export const ApplicantAccountBar: React.FC<ApplicantAccountBarProps> = ({ view, onChangeView }) => {
  const tab = (active: boolean) =>
    `px-3.5 py-1.5 rounded-lg text-xs font-semibold ${active ? 'bg-[#1B4938] text-white' : 'text-[#2D4439]'}`;

  return (
    <div role="tablist" aria-label="Menu pelamar" className="inline-flex p-1 rounded-xl bg-[#EBF1EE] border border-[#D5DFD9]">
      <button type="button" role="tab" aria-selected={view === 'apply'} onClick={() => onChangeView('apply')} className={tab(view === 'apply')}>
        Lamar Kerja
      </button>
      <button type="button" role="tab" aria-selected={view === 'mine'} onClick={() => onChangeView('mine')} className={tab(view === 'mine')}>
        Lamaran Saya
      </button>
    </div>
  );
};
