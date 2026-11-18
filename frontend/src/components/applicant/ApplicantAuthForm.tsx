import React, { useRef, useState } from 'react';
import { Check, Circle, UserRound } from 'lucide-react';
import type { ApplicantUser } from '../../types';
import { loginApplicant, registerApplicant } from '../../services/api';
import { PasswordInput } from '../ui/PasswordInput';
import { PASSWORD_RULES, isValidEmail, passwordMeetsRules } from '../../utils/password';
import { CONSENT_TEXT, CONSENT_VERSION } from '../../utils/consent';

interface ApplicantAuthFormProps {
  onSignedIn: (user: ApplicantUser) => void;
  onCancel: () => void;
}

type Field = 'name' | 'email' | 'password' | 'confirm' | 'consent';

const inputClass = (invalid: boolean) =>
  `w-full px-3 py-2 rounded-lg bg-[#FCFDFC] border text-sm text-[#13221C] outline-none ${
    invalid ? 'border-[#C24141] focus:border-[#C24141]' : 'border-[#D5DFD9] focus:border-[#1B4938]'
  }`;
const labelClass = 'block text-xs font-semibold text-[#2D4439] mb-1';

const FieldError: React.FC<{ id: string; message?: string }> = ({ id, message }) =>
  message ? (
    <p id={id} className="mt-1 text-[11px] text-[#8C1819]">
      {message}
    </p>
  ) : null;

export const ApplicantAuthForm: React.FC<ApplicantAuthFormProps> = ({ onSignedIn, onCancel }) => {
  const [mode, setMode] = useState<'masuk' | 'daftar'>('masuk');
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirm, setConfirm] = useState('');
  const [consent, setConsent] = useState(false);
  const [submitted, setSubmitted] = useState(false);
  const [serverError, setServerError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const nameRef = useRef<HTMLInputElement>(null);
  const emailRef = useRef<HTMLInputElement>(null);
  const passwordRef = useRef<HTMLInputElement>(null);
  const confirmRef = useRef<HTMLInputElement>(null);
  const consentRef = useRef<HTMLInputElement>(null);
  const registering = mode === 'daftar';

  const errors: Partial<Record<Field, string>> = {};
  if (registering && !fullName.trim()) errors.name = 'Nama lengkap wajib diisi.';
  if (!email.trim()) errors.email = 'Email wajib diisi.';
  else if (!isValidEmail(email)) errors.email = 'Format email belum benar, contoh: nama@email.com.';
  if (!password) errors.password = 'Kata sandi wajib diisi.';
  else if (registering && !passwordMeetsRules(password)) errors.password = 'Kata sandi belum memenuhi semua syarat.';
  if (registering) {
    if (!confirm) errors.confirm = 'Ulangi kata sandi.';
    else if (confirm !== password) errors.confirm = 'Kata sandi tidak sama.';
    if (!consent) errors.consent = 'Centang persetujuan ini untuk membuat akun.';
  }
  // Pesan muncul setelah tombol kirim ditekan, lalu ikut berubah saat mengetik. Tidak saat kolom
  // ditinggalkan: pesan yang muncul saat itu menggeser tombol sehingga klik pengguna meleset.
  const shown = (field: Field) => (submitted ? errors[field] : undefined);

  const switchMode = () => {
    setMode(registering ? 'masuk' : 'daftar');
    setPassword('');
    setConfirm('');
    setConsent(false);
    setSubmitted(false);
    setServerError(null);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitted(true);
    setServerError(null);
    const firstInvalid = (['name', 'email', 'password', 'confirm', 'consent'] as Field[]).find((f) => errors[f]);
    if (firstInvalid) {
      const refs = { name: nameRef, email: emailRef, password: passwordRef, confirm: confirmRef, consent: consentRef };
      refs[firstInvalid].current?.focus();
      return;
    }
    setBusy(true);
    try {
      const user = registering
        ? await registerApplicant(fullName.trim(), email.trim(), password, CONSENT_VERSION)
        : await loginApplicant(email.trim(), password);
      onSignedIn(user);
    } catch (err: unknown) {
      setServerError(err instanceof Error ? err.message : 'Gagal. Coba lagi.');
      if (!registering) setPassword('');
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="max-w-sm mx-auto mt-6 p-6 rounded-2xl border border-[#D5DFD9] bg-[#FCFDFC] shadow-tactile space-y-5">
      <div className="space-y-1">
        <h1 className="text-lg font-bold text-[#13221C] flex items-center gap-2">
          <UserRound className="w-5 h-5 text-[#1B4938]" />
          <span>{registering ? 'Buat Akun Pelamar' : 'Masuk Akun Pelamar'}</span>
        </h1>
        <p className="text-xs text-[#385145]">
          Untuk melamar, masuk atau buat akun dulu. Lamaran yang Anda kirim tercatat di &quot;Lamaran Saya&quot; dan
          tahapnya bisa dipantau.
        </p>
      </div>

      <form onSubmit={handleSubmit} noValidate className="space-y-4">
        {registering && (
          <div>
            <label htmlFor="ap-name" className={labelClass}>
              Nama lengkap
            </label>
            <input
              id="ap-name"
              ref={nameRef}
              type="text"
              autoComplete="name"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              maxLength={120}
              aria-invalid={!!shown('name') || undefined}
              aria-describedby={shown('name') ? 'ap-name-error' : undefined}
              className={inputClass(!!shown('name'))}
            />
            <FieldError id="ap-name-error" message={shown('name')} />
          </div>
        )}

        <div>
          <label htmlFor="ap-email" className={labelClass}>
            Email
          </label>
          <input
            id="ap-email"
            ref={emailRef}
            type="email"
            autoComplete="email"
            inputMode="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            aria-invalid={!!shown('email') || undefined}
            aria-describedby={shown('email') ? 'ap-email-error' : undefined}
            className={inputClass(!!shown('email'))}
          />
          <FieldError id="ap-email-error" message={shown('email')} />
        </div>

        <div>
          <label htmlFor="ap-password" className={labelClass}>
            Kata sandi
          </label>
          <PasswordInput
            id="ap-password"
            ref={passwordRef}
            autoComplete={registering ? 'new-password' : 'current-password'}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            invalid={!!shown('password')}
            aria-describedby={[shown('password') ? 'ap-password-error' : '', registering ? 'ap-password-rules' : '']
              .filter(Boolean)
              .join(' ') || undefined}
            className={inputClass(!!shown('password'))}
          />
          <FieldError id="ap-password-error" message={shown('password')} />
          {registering && (
            <ul id="ap-password-rules" aria-label="Syarat kata sandi" className="mt-2 space-y-1">
              {PASSWORD_RULES.map((rule) => {
                const ok = rule.test(password);
                return (
                  <li
                    key={rule.label}
                    className={`flex items-center gap-1.5 text-[11px] ${
                      ok ? 'text-[#1B6C47]' : shown('password') ? 'text-[#8C1819]' : 'text-[#385145]'
                    }`}
                  >
                    {ok ? <Check className="w-3.5 h-3.5" aria-hidden="true" /> : <Circle className="w-3 h-3" aria-hidden="true" />}
                    <span>{rule.label}</span>
                    <span className="sr-only">{ok ? '(terpenuhi)' : '(belum)'}</span>
                  </li>
                );
              })}
            </ul>
          )}
        </div>

        {registering && (
          <div>
            <label htmlFor="ap-confirm" className={labelClass}>
              Ulangi kata sandi
            </label>
            <PasswordInput
              id="ap-confirm"
              ref={confirmRef}
              autoComplete="new-password"
              value={confirm}
              onChange={(e) => setConfirm(e.target.value)}
              invalid={!!shown('confirm')}
              aria-describedby={shown('confirm') ? 'ap-confirm-error' : undefined}
              className={inputClass(!!shown('confirm'))}
            />
            <FieldError id="ap-confirm-error" message={shown('confirm')} />
            {!shown('confirm') && confirm && confirm === password && (
              <p className="mt-1 flex items-center gap-1 text-[11px] text-[#1B6C47]">
                <Check className="w-3.5 h-3.5" aria-hidden="true" />
                <span>Kata sandi sama</span>
              </p>
            )}
          </div>
        )}

        {registering && (
          <div>
            <label htmlFor="ap-consent" className="flex items-start gap-2.5 text-xs leading-relaxed text-[#2D4439] cursor-pointer">
              <input
                id="ap-consent"
                ref={consentRef}
                type="checkbox"
                checked={consent}
                onChange={(e) => setConsent(e.target.checked)}
                aria-invalid={!!shown('consent') || undefined}
                aria-describedby={shown('consent') ? 'ap-consent-error' : undefined}
                className={`mt-0.5 w-4 h-4 flex-shrink-0 accent-[#1B4938] ${shown('consent') ? 'outline outline-1 outline-[#C24141]' : ''}`}
              />
              <span>{CONSENT_TEXT}</span>
            </label>
            <FieldError id="ap-consent-error" message={shown('consent')} />
          </div>
        )}

        {serverError && (
          <p role="alert" className="p-3 rounded-lg bg-[#FDEEEE] border border-[#F2C4C4] text-xs text-[#8C1819]">
            {serverError}
          </p>
        )}

        <button
          type="submit"
          disabled={busy}
          className="w-full px-4 py-2.5 rounded-lg bg-[#1B4938] hover:bg-[#265B46] text-white text-xs font-bold disabled:opacity-60"
        >
          {busy ? 'Memeriksa…' : registering ? 'Buat Akun' : 'Masuk'}
        </button>
      </form>

      <div className="flex items-center justify-between text-xs">
        <button type="button" onClick={switchMode} className="font-semibold text-[#1B4938] underline">
          {registering ? 'Sudah punya akun? Masuk' : 'Belum punya akun? Daftar'}
        </button>
        <button type="button" onClick={onCancel} className="text-[#385145] hover:text-[#13221C]">
          Kembali
        </button>
      </div>
    </div>
  );
};
