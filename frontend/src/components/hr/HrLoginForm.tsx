import React, { useState } from 'react';
import { BarChart3, Lock, ShieldCheck } from 'lucide-react';
import type { AuthUser } from '../../types';
import { login } from '../../services/api';
import { PasswordInput } from '../ui/PasswordInput';
import { Brand } from '../layout/Navbar';
import { PortalSwitch } from '../ui/PortalSwitch';

interface HrLoginFormProps {
  onLoggedIn: (user: AuthUser) => void;
  onHome: () => void;
  onSwitchToApplicant: () => void;
}

const POINTS = [
  { icon: BarChart3, bg: 'bg-blue-600', text: 'Kandidat diurutkan dari skor tertinggi' },
  { icon: ShieldCheck, bg: 'bg-emerald-500', text: 'Tahap seleksi tetap diputuskan Recruiter' },
  { icon: Lock, bg: 'bg-slate-600', text: 'Setiap pembukaan kontak kandidat dicatat' },
];

export const HrLoginForm: React.FC<HrLoginFormProps> = ({ onLoggedIn, onHome, onSwitchToApplicant }) => {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      onLoggedIn(await login(username.trim(), password));
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Gagal masuk.');
    } finally {
      setBusy(false);
      setPassword('');
    }
  };

  return (
    <div className="flex flex-wrap min-h-screen bg-canvas">
      <section className="band band-recruiter band-grid on-dark flex-[1_1_420px] px-5 py-8 sm:px-12 sm:py-10 flex flex-col gap-8 sm:gap-12">
        <div aria-hidden="true">
          <div className="glow" style={{ width: 520, height: 520, background: '#1D4ED8', opacity: 0.45, top: -260, right: -40 }} />
        </div>
        <Brand onClick={onHome} subtitle="Portal Recruiter" tone="recruiter" />
        <div className="flex flex-col gap-5 sm:mt-10">
          <p className="rv d1 m-0 font-display font-extrabold text-[32px] sm:text-[44px] leading-[1.1] tracking-[-0.03em]">
            Tinjau kandidat yang sudah dinilai AI.
          </p>
          <p className="rv d2 m-0 text-lg leading-relaxed text-slate-300">
            Tidak ada penolakan otomatis; tahap kandidat diubah oleh Recruiter.
          </p>
        </div>
        <ul className="rv d3 hidden sm:flex list-none m-0 p-0 flex-col gap-3.5">
          {POINTS.map(({ icon: Icon, bg, text }, i) => (
            <li
              key={text}
              className="float-y flex gap-3.5 items-center px-[18px] py-4 rounded-2xl bg-white/[.06] border border-white/[.12] backdrop-blur"
              style={{ animationDelay: `${-1.6 * i}s` }}
            >
              <span className={`w-9 h-9 rounded-[10px] ${bg} flex items-center justify-center flex-shrink-0`}>
                <Icon aria-hidden="true" className="w-[18px] h-[18px] text-white" />
              </span>
              <span className="text-[15px] leading-normal">{text}</span>
            </li>
          ))}
        </ul>
      </section>

      <main
        id="konten"
        aria-labelledby="hr-login-title"
        className="flex-[1_1_520px] px-4 py-10 sm:px-12 sm:py-14 flex justify-center items-start sm:items-center"
      >
        <div className="rv d2 w-full max-w-[440px] flex flex-col gap-6">
          <PortalSwitch active="hr" onSelect={() => onSwitchToApplicant()} />
          <span aria-hidden="true" className="w-14 h-14 rounded-2xl bg-slate-900 text-white flex items-center justify-center shadow-[0_10px_24px_-8px_rgba(15,23,42,.5)]">
            <Lock className="w-6 h-6" />
          </span>
          <div className="flex flex-col gap-1.5">
            <h1 id="hr-login-title" className="m-0 font-display font-bold text-[28px] tracking-[-0.02em] text-slate-900">
              Masuk Halaman Recruiter
            </h1>
            <p className="m-0 text-[15px] leading-relaxed text-slate-600">
              Daftar kandidat, skor, data kontak, dan pengaturan lowongan hanya untuk akun Recruiter.
            </p>
          </div>

          <form onSubmit={handleSubmit} className="flex flex-col gap-[18px]">
            <div>
              <label htmlFor="hr-username" className="field-label">
                Username
              </label>
              <input
                id="hr-username"
                type="text"
                autoComplete="username"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                required
                className="field"
              />
            </div>
            <div>
              <label htmlFor="hr-password" className="field-label">
                Kata sandi
              </label>
              <PasswordInput
                id="hr-password"
                autoComplete="current-password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                className="field"
              />
            </div>

            {error && (
              <p role="alert" className="m-0 p-3.5 rounded-xl bg-red-50 border border-red-200 text-[15px] text-red-700">
                {error}
              </p>
            )}

            <button type="submit" disabled={busy} className="btn btn-primary btn-lg w-full">
              {busy ? 'Memeriksa…' : 'Masuk'}
            </button>
          </form>
        </div>
      </main>
    </div>
  );
};
