import React from 'react';
import { ArrowLeft, ArrowRight, MapPin } from 'lucide-react';
import type { JobPositionRequirement } from '../../types';
import { formatDurationMonths, formatRupiah } from '../../utils/formatters';
import { splitQualifications } from '../../utils/qualifications';

const WORK_MODEL_LABEL: Record<string, string> = { WFO: 'Kerja di kantor', HYBRID: 'Hybrid', REMOTE: 'Remote' };

const Section: React.FC<{ title: string; items: string[] }> = ({ title, items }) =>
  items.length === 0 ? null : (
    <section className="flex flex-col gap-2.5">
      <h2 className="m-0 font-display font-bold text-lg text-slate-900">{title}</h2>
      <ul className="m-0 pl-5 list-disc flex flex-col gap-1.5 text-[15px] leading-relaxed text-slate-700">
        {items.map((it) => (
          <li key={it}>{it}</li>
        ))}
      </ul>
    </section>
  );

const Fact: React.FC<{ label: string; children: React.ReactNode }> = ({ label, children }) => (
  <div className="p-3.5 rounded-xl bg-slate-50 border border-slate-200">
    <dt className="text-[13px] text-slate-600">{label}</dt>
    <dd className="m-0 text-[15px] font-semibold text-slate-900">{children}</dd>
  </div>
);

interface VacancyDetailProps {
  vacancy: JobPositionRequirement;
  onBack: () => void;
  onApply: () => void;
}

/** Halaman detail satu lowongan untuk pelamar. Bobot dan tier kampus tidak ikut dikirim ke pelamar. */
export const VacancyDetail: React.FC<VacancyDetailProps> = ({ vacancy, onBack, onApply }) => (
  <article className="rv d2 card card-raised p-6 sm:p-9 flex flex-col gap-7">
    <div className="flex flex-wrap items-start justify-between gap-4">
      <div className="flex flex-col gap-2 min-w-0">
        <h2 className="m-0 font-display font-extrabold text-[26px] sm:text-3xl tracking-[-0.02em] text-slate-900 break-words">
          {vacancy.position_title}
        </h2>
        <span className="flex items-center gap-1.5 text-[15px] text-slate-600">
          <MapPin aria-hidden="true" className="w-4 h-4 flex-shrink-0" />
          {vacancy.work_location}
        </span>
      </div>
      {vacancy.is_program_vacancy && (
        <span className="px-2.5 py-1 rounded-lg bg-amber-50 text-amber-800 text-[13px] font-semibold">Program</span>
      )}
    </div>

    <dl className="m-0 grid gap-3 grid-cols-1 sm:grid-cols-2 lg:grid-cols-4">
      <Fact label="Model kerja">{WORK_MODEL_LABEL[vacancy.work_model] ?? vacancy.work_model}</Fact>
      <Fact label="Pengalaman">{formatDurationMonths(vacancy.required_experience_months)}</Fact>
      <Fact label="Pendidikan minimum">
        {vacancy.required_education_level} (IPK {vacancy.minimum_gpa})
      </Fact>
      <Fact label="Rentang gaji">
        {formatRupiah(vacancy.salary_bracket_min)} - {formatRupiah(vacancy.salary_bracket_max)}
      </Fact>
    </dl>

    <Section title="Kompetensi yang dicari" items={vacancy.key_competencies} />
    <Section title="Pengalaman yang dicari" items={vacancy.experience_requirements ?? []} />
    {(() => {
      const { duties, main, bonus } = splitQualifications(vacancy.key_qualifications ?? []);
      return (
        <>
          <Section title="Tanggung jawab" items={duties} />
          <Section title="Kualifikasi" items={main} />
          <Section title="Nilai tambah" items={bonus} />
        </>
      );
    })()}
    <Section title="Jurusan yang direkomendasikan" items={vacancy.recommended_majors} />

    <div className="flex flex-wrap gap-3 pt-5 border-t border-slate-100">
      <button type="button" onClick={onBack} className="btn btn-secondary">
        <ArrowLeft aria-hidden="true" className="w-4 h-4" />
        <span>Kembali ke daftar lowongan</span>
      </button>
      <button type="button" onClick={onApply} className="btn btn-primary">
        <span>Lamar posisi ini</span>
        <ArrowRight aria-hidden="true" className="arr w-4 h-4" />
      </button>
    </div>
  </article>
);
