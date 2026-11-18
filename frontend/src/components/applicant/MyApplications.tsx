import React, { useEffect, useState } from 'react';
import { ApiError, fetchMyApplications } from '../../services/api';
import type { ApplicantApplication } from '../../types';

interface MyApplicationsProps {
  onSessionExpired: () => void;
  onApply: () => void;
}

export const MyApplications: React.FC<MyApplicationsProps> = ({ onSessionExpired, onApply }) => {
  const [items, setItems] = useState<ApplicantApplication[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    fetchMyApplications().then(
      (list) => !cancelled && setItems(list),
      (err: unknown) => {
        if (cancelled) return;
        if (err instanceof ApiError && err.status === 401) onSessionExpired();
        else setError(err instanceof Error ? err.message : 'Lamaran gagal dimuat.');
      }
    );
    return () => {
      cancelled = true;
    };
  }, [onSessionExpired]);

  if (error) {
    return (
      <p role="alert" className="p-4 rounded-xl border border-[#F6C1C1] bg-[#FCEBEB] text-xs text-[#8C1819]">
        {error}
      </p>
    );
  }
  if (!items) return <p className="text-xs text-[#385145]">Memuat lamaran…</p>;

  return (
    <section className="space-y-4">
      <div>
        <h1 className="text-xl font-bold text-[#13221C]">Lamaran Saya</h1>
        <p className="text-xs text-[#385145] mt-0.5">
          Tahap lamaran diubah oleh Recruiter, jadi bisa berubah sewaktu-waktu.
        </p>
      </div>

      {items.length === 0 ? (
        <div className="p-8 rounded-xl border border-[#D5DFD9] bg-[#FCFDFC] text-center space-y-3">
          <p className="text-sm text-[#13221C] font-semibold">Belum ada lamaran di akun ini.</p>
          <button
            type="button"
            onClick={onApply}
            className="px-4 py-2 rounded-lg bg-[#1B4938] hover:bg-[#265B46] text-white text-xs font-bold"
          >
            Lihat Lowongan
          </button>
        </div>
      ) : (
        <ul className="space-y-2">
          {items.map((item) => (
            <li
              key={item.application_id}
              className="p-4 rounded-xl border border-[#D5DFD9] bg-[#FCFDFC] flex flex-wrap items-center justify-between gap-2"
            >
              <div>
                <p className="text-sm font-bold text-[#13221C]">{item.position_title}</p>
                <p className="text-[11px] font-mono text-[#385145]">{item.application_id}</p>
              </div>
              <span className="px-2.5 py-1 rounded-full bg-[#EBF6EF] border border-[#BBE5CD] text-xs font-semibold text-[#124B2E]">
                {item.status_label}
              </span>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
};
