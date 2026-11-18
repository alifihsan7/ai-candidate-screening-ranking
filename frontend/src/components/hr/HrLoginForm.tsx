import React, { useState } from 'react';
import { Lock } from 'lucide-react';
import type { AuthUser } from '../../types';
import { login } from '../../services/api';
import { PasswordInput } from '../ui/PasswordInput';

interface HrLoginFormProps {
  onLoggedIn: (user: AuthUser) => void;
}

export const HrLoginForm: React.FC<HrLoginFormProps> = ({ onLoggedIn }) => {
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
    <div className="max-w-sm mx-auto mt-10 p-6 rounded-2xl border border-[#D5DFD9] bg-[#FCFDFC] shadow-tactile space-y-5">
      <div className="space-y-1">
        <h1 className="text-lg font-bold text-[#13221C] flex items-center gap-2">
          <Lock className="w-5 h-5 text-[#1B4938]" />
          <span>Masuk Halaman Recruiter</span>
        </h1>
        <p className="text-xs text-[#385145]">
          Daftar kandidat, skor, data kontak, dan pengaturan lowongan hanya untuk akun Recruiter.
        </p>
      </div>

      <form onSubmit={handleSubmit} className="space-y-4">
        <div>
          <label htmlFor="hr-username" className="block text-xs font-semibold text-[#2D4439] mb-1">
            Username
          </label>
          <input
            id="hr-username"
            type="text"
            autoComplete="username"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            required
            className="w-full px-3 py-2 rounded-lg bg-[#FCFDFC] border border-[#D5DFD9] text-sm text-[#13221C] focus:border-[#1B4938] outline-none"
          />
        </div>
        <div>
          <label htmlFor="hr-password" className="block text-xs font-semibold text-[#2D4439] mb-1">
            Kata sandi
          </label>
          <PasswordInput
            id="hr-password"
            autoComplete="current-password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
            className="w-full px-3 py-2 rounded-lg bg-[#FCFDFC] border border-[#D5DFD9] text-sm text-[#13221C] focus:border-[#1B4938] outline-none"
          />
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
          {busy ? 'Memeriksa…' : 'Masuk'}
        </button>
      </form>
    </div>
  );
};
