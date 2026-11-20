import React, { useEffect, useState } from 'react';
import { ApiError, fetchMyApplications } from '../../services/api';
import { ArrowRight, Briefcase, FileText } from 'lucide-react';
import { ApplicationFormDialog } from '../hr/ApplicationFormDialog';
import type { ApplicantApplication } from '../../types';

interface MyApplicationsProps {
  onSessionExpired: () => void;
  onApply: () => void;
}

export const MyApplications: React.FC<MyApplicationsProps> = ({ onSessionExpired, onApply }) => {
  const [items, setItems] = useState<ApplicantApplication[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [openId, setOpenId] = useState<string | null>(null);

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
      <p role="alert" className="rv m-0 p-4 rounded-2xl border border-red-200 bg-red-50 text-[15px] text-red-700">
        {error}
      </p>
    );
  }
  if (!items) {
    return (
      <div className="card p-6 flex flex-col gap-4" aria-busy="true">
        <p className="m-0 text-[15px] text-slate-600">Memuat lamaran…</p>
        {[0, 1].map((i) => (
          <div key={i} className="flex items-center gap-4">
            <span className="skeleton w-11 h-11 !rounded-xl" />
            <span className="flex-1 flex flex-col gap-2">
              <span className="skeleton h-4 w-1/2" />
              <span className="skeleton h-3 w-1/4" />
            </span>
          </div>
        ))}
      </div>
    );
  }

  if (items.length === 0) {
    return (
      <div className="rv d3 card card-raised p-8 sm:p-12 text-center flex flex-col items-center gap-4">
        <span className="w-14 h-14 rounded-2xl bg-blue-50 text-accent flex items-center justify-center">
          <Briefcase aria-hidden="true" className="w-7 h-7" />
        </span>
        <p className="m-0 text-lg text-slate-900 font-semibold">Belum ada lamaran di akun ini.</p>
        <button type="button" onClick={onApply} className="btn btn-primary">
          Lihat Lowongan
          <ArrowRight aria-hidden="true" className="arr w-4 h-4" />
        </button>
      </div>
    );
  }

  return (
    <>
    <ul className="list-none m-0 p-0 flex flex-col gap-3">
      {items.map((item, i) => (
        <li
          key={item.application_id}
          style={{ animationDelay: `${0.2 + Math.min(i, 8) * 0.06}s` }}
          className="rv lift card !rounded-[18px] p-5 sm:px-6 flex flex-wrap items-center justify-between gap-3"
        >
          <div className="flex items-center gap-4 min-w-0">
            <span aria-hidden="true" className="w-11 h-11 rounded-xl bg-slate-100 text-slate-700 flex items-center justify-center flex-shrink-0">
              <Briefcase className="w-5 h-5" />
            </span>
            <div className="min-w-0">
              <p className="m-0 font-display text-lg font-bold text-slate-900 break-words">{item.position_title}</p>
              <p className="m-0 text-[13px] font-mono text-slate-600">{item.application_id}</p>
            </div>
          </div>
          <span className="flex flex-wrap items-center gap-3">
            <span className="px-3 py-1.5 rounded-full bg-blue-50 text-sm font-semibold text-blue-700">
              {item.status_label}
            </span>
            <button
              type="button"
              onClick={() => setOpenId(item.application_id)}
              aria-haspopup="dialog"
              className="btn btn-secondary"
            >
              <FileText aria-hidden="true" className="w-4 h-4" />
              <span>Lihat formulir</span>
            </button>
          </span>
        </li>
      ))}
    </ul>
    {openId && <ApplicationFormDialog applicationId={openId} mode="applicant" onClose={() => setOpenId(null)} />}
    </>
  );
};
