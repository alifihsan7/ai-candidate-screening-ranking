import React from 'react';
import { ArrowRight, BarChart3, UserRound } from 'lucide-react';
import { PageBand } from '../layout/PageBand';
import { Brand } from '../layout/Navbar';

interface PortalLandingProps {
  onSelect: (portal: 'home' | 'applicant' | 'hr') => void;
  openPositions: string[];
}

const CARDS = [
  {
    portal: 'applicant' as const,
    icon: UserRound,
    chip: 'bg-accent shadow-[0_10px_24px_-8px_rgba(37,99,235,.6)]',
    actionColor: 'text-accent',
    title: 'Saya Pelamar',
    text: 'Lihat lowongan yang dibuka, kirim lamaran, dan pantau tahap lamaran Anda dengan akun.',
    action: 'Masuk sebagai pelamar',
  },
  {
    portal: 'hr' as const,
    icon: BarChart3,
    chip: 'bg-slate-900 shadow-[0_10px_24px_-8px_rgba(15,23,42,.5)]',
    actionColor: 'text-slate-900',
    title: 'Recruiter',
    text: 'Tinjau daftar kandidat, ubah tahap seleksi, dan kelola lowongan. Perlu akun Recruiter.',
    action: 'Masuk sebagai Recruiter',
  },
];

const STEPS = [
  { title: 'Buat akun', text: 'Satu akun untuk semua lamaran Anda.' },
  { title: 'Unggah CV', text: 'Formulir terisi otomatis dari CV. Tanpa CV juga bisa.' },
  { title: 'Tinjau dan kirim', text: 'Periksa isian, lalu kirim lamaran.' },
  { title: 'Pantau tahapnya', text: 'Lihat perkembangan di "Lamaran Saya".' },
];

export const PortalLanding: React.FC<PortalLandingProps> = ({ onSelect, openPositions }) => (
  <>
    <PageBand
      tone="applicant"
      glow="home"
      header={
        <header className="py-5">
          <Brand onClick={() => onSelect('home')} />
        </header>
      }
      bottomSpace="pt-10 sm:pt-16 pb-32 sm:pb-36"
    >
      <div className="flex flex-col gap-6">
        {openPositions.length > 0 && (
          <p className="rv d1 self-start inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-white/10 border border-white/20 text-sm font-medium">
            <span aria-hidden="true" className="w-2 h-2 rounded-full bg-emerald-400" />
            {openPositions.length} lowongan sedang dibuka
          </p>
        )}
        <h1 className="rv d2 m-0 max-w-[820px] font-display font-extrabold text-[40px] sm:text-[60px] leading-[1.08] tracking-[-0.03em]">
          Rekrutmen <span className="mark">TIG</span>
        </h1>
        <p className="rv d3 m-0 max-w-[620px] text-lg sm:text-[19px] leading-relaxed text-slate-300">
          Pilih bagian yang ingin Anda buka.
        </p>
      </div>
    </PageBand>

    <main id="konten" className="relative max-w-[1200px] w-full mx-auto -mt-24 px-4 sm:px-6 pb-16 flex flex-col gap-14">
      <div className="grid gap-6 md:grid-cols-2">
        {CARDS.map(({ portal, icon: Icon, chip, actionColor, title, text, action }, i) => (
          <button
            key={portal}
            type="button"
            onClick={() => onSelect(portal)}
            className={`door rv ${i === 0 ? 'd4' : 'd5'} card text-left p-7 sm:p-9 flex flex-col gap-6 shadow-tactile`}
          >
            <span className={`chip w-14 h-14 rounded-2xl text-white flex items-center justify-center ${chip}`}>
              <Icon aria-hidden="true" className="w-[26px] h-[26px]" strokeWidth={1.8} />
            </span>
            <span className="flex flex-col gap-2.5">
              <span className="font-display font-bold text-[26px] tracking-[-0.01em] text-slate-900">{title}</span>
              <span className="text-base leading-relaxed text-slate-600">{text}</span>
            </span>
            <span className={`mt-auto inline-flex items-center gap-2.5 text-base font-semibold ${actionColor}`}>
              {action}
              <ArrowRight aria-hidden="true" className="arr w-[18px] h-[18px]" />
            </span>
          </button>
        ))}
      </div>

      <section aria-labelledby="alur" className="rv d6 flex flex-col gap-7">
        <h2 id="alur" className="m-0 font-display font-bold text-[30px] tracking-[-0.02em] text-slate-900">
          Cara melamar
        </h2>
        <ol className="list-none m-0 p-0 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {STEPS.map((s, i) => (
            <li key={s.title} className="lift card !rounded-2xl p-6 flex flex-col gap-3">
              <span className="font-display font-extrabold text-[15px] text-accent">{String(i + 1).padStart(2, '0')}</span>
              <span className="text-[17px] font-semibold text-slate-900">{s.title}</span>
              <span className="text-[15px] leading-relaxed text-slate-600">{s.text}</span>
            </li>
          ))}
        </ol>
      </section>

      {openPositions.length > 0 && (
        <div aria-label="Posisi yang dibuka" role="region" className="overflow-hidden border-y border-slate-200 py-[18px]">
          <div className="ticker font-display font-bold text-xl text-slate-500">
            {[0, 1].map((copy) =>
              openPositions.map((title, i) => (
                <React.Fragment key={`${copy}-${i}`}>
                  <span aria-hidden={copy === 1 || undefined}>{title}</span>
                  <span aria-hidden="true">·</span>
                </React.Fragment>
              ))
            )}
          </div>
        </div>
      )}
    </main>
  </>
);
