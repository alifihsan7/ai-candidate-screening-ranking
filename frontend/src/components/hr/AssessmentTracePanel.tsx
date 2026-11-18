import React, { useEffect, useState } from 'react';
import type { AssessmentTrace, TraceEntry } from '../../types';
import { fetchAssessmentTrace } from '../../services/api';

const GROUP_TITLES: Record<TraceEntry['group'], string> = {
  akhir: 'Penilaian keseluruhan',
  subskor: 'Penilaian per kriteria',
  kampus: 'Kampus',
  persyaratan: 'Kompetensi dan kualifikasi',
  faktor: 'Faktor penentu',
  lain: 'Lainnya',
};

const pct = (value: number) => `${Math.round(value * 100)}%`;

const Distribution: React.FC<{ items: NonNullable<TraceEntry['distribution']> }> = ({ items }) => (
  <ul className="list-none m-0 p-0 flex flex-col gap-1.5">
    {items.map((it) => (
      <li key={it.label} className="flex items-center gap-3 text-[13px] text-slate-600">
        <span className="flex-1 min-w-0">{it.label}</span>
        <span aria-hidden="true" className="w-24 h-1.5 rounded-full bg-slate-200 overflow-hidden flex-shrink-0">
          <span className="block h-full bg-blue-400" style={{ width: pct(it.probability) }} />
        </span>
        <span className="w-10 text-right tabular-nums">{pct(it.probability)}</span>
      </li>
    ))}
  </ul>
);

const Entry: React.FC<{ entry: TraceEntry }> = ({ entry }) => {
  let answer: React.ReactNode;
  if (entry.kind === 'score') {
    answer = (
      <>
        <strong className="font-display text-[17px] tabular-nums text-slate-900">{Math.round(entry.percent ?? 0)}</strong>
        {entry.level_text && <span className="text-sm text-slate-700"> · {entry.level_text}</span>}
      </>
    );
  } else if (entry.kind === 'choice') {
    answer = <strong className="text-slate-900">{entry.choice}</strong>;
  } else {
    answer = (
      <>
        <strong className="text-slate-900">{entry.verdict}</strong>
        <span className="text-sm text-slate-700"> · peluang {pct(entry.probability ?? 0)}</span>
      </>
    );
  }
  return (
    <li className="py-3 border-t border-slate-100 first:border-t-0 flex flex-col gap-1.5">
      <div className="flex flex-wrap justify-between gap-x-4 gap-y-1 text-[15px]">
        <span className="font-semibold text-slate-800">{entry.label}</span>
        <span>{answer}</span>
      </div>
      {typeof entry.confidence === 'number' && (
        <p className="m-0 text-[13px] text-slate-600">Keyakinan Jev: {pct(entry.confidence)}</p>
      )}
      {entry.distribution && entry.distribution.length > 1 && <Distribution items={entry.distribution} />}
    </li>
  );
};

/** Jawaban Jev per pertanyaan. Jev hanya menjawab angka dan pilihan, bukan menulis alasan. */
export const AssessmentTracePanel: React.FC<{ applicationId: string }> = ({ applicationId }) => {
  const [open, setOpen] = useState(false);
  const [trace, setTrace] = useState<AssessmentTrace | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!open || trace || error) return;
    let alive = true;
    fetchAssessmentTrace(applicationId)
      .then((t) => alive && setTrace(t))
      .catch((e: unknown) => alive && setError(e instanceof Error ? e.message : 'Gagal memuat jejak penilaian'));
    return () => {
      alive = false;
    };
  }, [open, trace, error, applicationId]);

  const groups = (['akhir', 'subskor', 'kampus', 'persyaratan', 'faktor', 'lain'] as const)
    .map((g) => ({ g, items: trace?.entries.filter((e) => e.group === g) ?? [] }))
    .filter((x) => x.items.length > 0);

  return (
    <section className="rv d4 card lift-soft p-5 sm:p-7 flex flex-col gap-4" aria-labelledby="jejak">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 id="jejak" className="m-0 font-display text-xl font-bold text-slate-900">
          Jejak penilaian AI
        </h2>
        <button
          type="button"
          onClick={() => setOpen((v) => !v)}
          aria-expanded={open}
          className="btn btn-secondary"
        >
          {open ? 'Sembunyikan' : 'Lihat jawaban Jev'}
        </button>
      </div>
      <p className="m-0 text-sm text-slate-600">
        Jawaban Jev untuk tiap pertanyaan penilaian. Jev menjawab angka dan pilihan, tidak menulis alasan, jadi yang
        tampil adalah jawabannya dan sebaran peluangnya.
      </p>
      {open && !trace && !error && <p className="m-0 text-sm text-slate-600">Memuat…</p>}
      {open && error && (
        <p role="alert" className="m-0 p-3.5 rounded-xl bg-red-50 border border-red-200 text-[15px] text-red-700">
          {error}
        </p>
      )}
      {open && trace && (
        <div className="flex flex-col gap-5">
          <p className="m-0 text-[13px] text-slate-600">
            Model {trace.model} · aturan {trace.rubric_version} · {new Date(trace.created_at).toLocaleString('id-ID')} ·{' '}
            <span className="font-mono">{trace.assessment_id}</span>
          </p>
          {groups.map(({ g, items }) => (
            <div key={g} className="flex flex-col">
              <h3 className="m-0 mb-1 text-[15px] font-bold text-slate-900">{GROUP_TITLES[g]}</h3>
              <ul className="list-none m-0 p-0">
                {items.map((e) => (
                  <Entry key={e.key} entry={e} />
                ))}
              </ul>
            </div>
          ))}
        </div>
      )}
    </section>
  );
};
