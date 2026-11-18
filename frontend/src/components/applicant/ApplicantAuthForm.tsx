import React, { useState } from 'react';
import { UserRound } from 'lucide-react';
import type { ApplicantUser } from '../../types';
import { loginApplicant, registerApplicant } from '../../services/api';

interface ApplicantAuthFormProps {
  onSignedIn: (user: ApplicantUser) => void;
  onCancel: () => void;
}

const INPUT =
  'w-full px-3 py-2 rounded-lg bg-[#FCFDFC] border border-[#D5DFD9] text-sm text-[#13221C] focus:border-[#1B4938] outline-none';

export const ApplicantAuthForm: React.FC<ApplicantAuthFormProps> = ({ onSignedIn, onCancel }) => {
  const [mode, setMode] = useState<'masuk' | 'daftar'>('masuk');
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const user =
        mode === 'masuk'
          ? await loginApplicant(email.trim(), password)
          : await registerApplicant(fullName.trim(), email.trim(), password);
      onSignedIn(user);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Gagal. Coba lagi.');
    } finally {
      setBusy(false);
      setPassword('');
    }
  };

  return (
    <div className="max-w-sm mx-auto mt-6 p-6 rounded-2xl border border-[#D5DFD9] bg-[#FCFDFC] shadow-tactile space-y-5">
      <div className="space-y-1">
        <h1 className="text-lg font-bold text-[#13221C] flex items-center gap-2">
          <UserRound className="w-5 h-5 text-[#1B4938]" />
          <span>{mode === 'masuk' ? 'Masuk Akun Pelamar' : 'Buat Akun Pelamar'}</span>
        </h1>
        <p className="text-xs text-[#385145]">
          Dengan akun, lamaran yang Anda kirim tercatat di &quot;Lamaran Saya&quot; dan tahapnya bisa dipantau. Melamar
          tanpa akun tetap bisa.
        </p>
      </div>

      <form onSubmit={handleSubmit} className="space-y-4">
        {mode === 'daftar' && (
          <div>
            <label htmlFor="ap-name" className="block text-xs font-semibold text-[#2D4439] mb-1">
              Nama lengkap
            </label>
            <input
              id="ap-name"
              type="text"
              autoComplete="name"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              required
              maxLength={120}
              className={INPUT}
            />
          </div>
        )}
        <div>
          <label htmlFor="ap-email" className="block text-xs font-semibold text-[#2D4439] mb-1">
            Email
          </label>
          <input
            id="ap-email"
            type="email"
            autoComplete="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
            className={INPUT}
          />
        </div>
        <div>
          <label htmlFor="ap-password" className="block text-xs font-semibold text-[#2D4439] mb-1">
            Kata sandi
          </label>
          <input
            id="ap-password"
            type="password"
            autoComplete={mode === 'masuk' ? 'current-password' : 'new-password'}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
            minLength={mode === 'daftar' ? 10 : undefined}
            className={INPUT}
          />
          {mode === 'daftar' && <p className="mt-1 text-[11px] text-[#385145]">Minimal 10 karakter.</p>}
        </div>

        {error && (
          <p role="alert" className="text-xs text-[#8C1819]">
            {error}
          </p>
        )}

        <button
          type="submit"
          disabled={busy}
          className="w-full px-4 py-2.5 rounded-lg bg-[#1B4938] hover:bg-[#265B46] text-white text-xs font-bold disabled:opacity-60"
        >
          {busy ? 'Memeriksa…' : mode === 'masuk' ? 'Masuk' : 'Buat Akun'}
        </button>
      </form>

      <div className="flex items-center justify-between text-xs">
        <button
          type="button"
          onClick={() => {
            setMode(mode === 'masuk' ? 'daftar' : 'masuk');
            setError(null);
          }}
          className="font-semibold text-[#1B4938] underline"
        >
          {mode === 'masuk' ? 'Belum punya akun? Daftar' : 'Sudah punya akun? Masuk'}
        </button>
        <button type="button" onClick={onCancel} className="text-[#385145] hover:text-[#13221C]">
          Kembali
        </button>
      </div>
    </div>
  );
};
