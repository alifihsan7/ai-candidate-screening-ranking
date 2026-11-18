import React from 'react';
import { ArrowRight, BarChart3, UserCheck } from 'lucide-react';

interface PortalLandingProps {
  onSelect: (portal: 'applicant' | 'hr') => void;
}

const CARDS = [
  {
    portal: 'applicant' as const,
    icon: UserCheck,
    title: 'Saya Pelamar',
    text: 'Lihat lowongan yang dibuka, kirim lamaran, dan pantau tahap lamaran Anda dengan akun.',
    action: 'Masuk sebagai pelamar',
  },
  {
    portal: 'hr' as const,
    icon: BarChart3,
    title: 'HR / Admin',
    text: 'Tinjau daftar kandidat, ubah tahap seleksi, dan kelola lowongan. Perlu akun dari admin.',
    action: 'Masuk sebagai HR atau admin',
  },
];

export const PortalLanding: React.FC<PortalLandingProps> = ({ onSelect }) => (
  <div className="max-w-3xl mx-auto py-8 sm:py-14 space-y-8">
    <div className="space-y-2 text-center">
      <h1 className="text-2xl sm:text-3xl font-bold tracking-tight text-[#13221C]">Rekrutmen TIG</h1>
      <p className="text-sm text-[#385145]">Pilih bagian yang ingin Anda buka.</p>
    </div>

    <div className="grid gap-4 sm:grid-cols-2">
      {CARDS.map(({ portal, icon: Icon, title, text, action }) => (
        <button
          key={portal}
          type="button"
          onClick={() => onSelect(portal)}
          className="group text-left p-6 rounded-2xl border border-[#D5DFD9] bg-[#FCFDFC] shadow-tactile hover:border-[#1B4938] transition-colors space-y-4"
        >
          <span className="w-10 h-10 rounded-xl bg-[#EBF6EF] border border-[#BBE5CD] flex items-center justify-center text-[#1B4938]">
            <Icon className="w-5 h-5" />
          </span>
          <span className="block space-y-1.5">
            <span className="block text-base font-bold text-[#13221C]">{title}</span>
            <span className="block text-xs leading-relaxed text-[#385145]">{text}</span>
          </span>
          <span className="inline-flex items-center gap-1.5 text-xs font-bold text-[#1B4938]">
            {action}
            <ArrowRight className="w-3.5 h-3.5 transition-transform group-hover:translate-x-0.5" />
          </span>
        </button>
      ))}
    </div>
  </div>
);
