import React, { useRef, useState } from 'react';
import { Activity, Check, Circle, FileText, Lock } from 'lucide-react';
import type { ApplicantUser } from '../../types';
import { loginApplicant, registerApplicant } from '../../services/api';
import { PasswordInput } from '../ui/PasswordInput';
import { Brand } from '../layout/Navbar';
import { PortalSwitch } from '../ui/PortalSwitch';
import { PASSWORD_RULES, isValidEmail, passwordMeetsRules } from '../../utils/password';
import { CONSENT_TEXT, CONSENT_VERSION } from '../../utils/consent';

interface ApplicantAuthFormProps {
  onSignedIn: (user: ApplicantUser) => void;
  onCancel: () => void;
  onSwitchToRecruiter: () => void;
}

type Field = 'name' | 'email' | 'password' | 'confirm' | 'consent';

const FieldError: React.FC<{ id: string; message?: string }> = ({ id, message }) =>
  message ? (
    <p id={id} className="mt-1.5 text-sm text-red-700">
      {message}
    </p>
  ) : null;

// Kekuatan sandi dari jumlah syarat yang terpenuhi
const METER = [
  { width: 6, color: '#CBD5E1', label: 'Belum ada kata sandi', text: 'text-slate-600' },
  { width: 33, color: '#EF4444', label: 'Lemah', text: 'text-red-700' },
  { width: 66, color: '#F59E0B', label: 'Cukup', text: 'text-amber-700' },
  { width: 100, color: '#10B981', label: 'Kuat · semua syarat terpenuhi', text: 'text-emerald-700' },
];

const PERKS = [
  { icon: FileText, bg: 'bg-accent', text: 'CV dibaca otomatis untuk mengisi formulir' },
  { icon: Activity, bg: 'bg-sky-500', text: 'Tahap lamaran bisa dipantau kapan saja' },
  { icon: Lock, bg: 'bg-emerald-500', text: 'Nama dan kontak tidak dipakai dalam penilaian' },
];

export const ApplicantAuthForm: React.FC<ApplicantAuthFormProps> = ({ onSignedIn, onCancel, onSwitchToRecruiter }) => {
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

  const met = PASSWORD_RULES.filter((r) => r.test(password)).length;
  const meter = password ? METER[met] : METER[0];

  return (
    <div className="flex flex-wrap min-h-screen bg-canvas">
      <section className="band band-applicant band-dots on-dark flex-[1_1_420px] px-5 py-8 sm:px-12 sm:py-10 flex flex-col gap-8 sm:gap-12">
        <div aria-hidden="true">
          <div className="glow" style={{ width: 480, height: 480, background: '#2563EB', opacity: 0.5, bottom: -160, left: -120 }} />
        </div>
        <Brand onClick={onCancel} subtitle="Portal Pelamar" />
        <div className="flex flex-col gap-5 sm:mt-10">
          <p className="rv d1 m-0 font-display font-extrabold text-[32px] sm:text-[44px] leading-[1.1] tracking-[-0.03em]">
            Satu akun untuk semua lamaran Anda.
          </p>
          <p className="rv d2 m-0 text-lg leading-relaxed text-slate-300">
            Lamar beberapa posisi, lalu pantau tahap setiap lamaran tanpa perlu mengisi ulang.
          </p>
        </div>
        <ul className="rv d3 hidden sm:flex list-none m-0 p-0 flex-col gap-3.5">
          {PERKS.map(({ icon: Icon, bg, text }, i) => (
            <li
              key={text}
              className="float-y flex gap-3.5 items-center px-[18px] py-4 rounded-2xl bg-white/[.07] border border-white/[.14] backdrop-blur"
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
        aria-labelledby="auth-title"
        className="flex-[1_1_520px] px-4 py-10 sm:px-12 sm:py-14 flex justify-center items-start"
      >
        <div className="rv d2 w-full max-w-[480px] flex flex-col gap-6">
          <PortalSwitch active="applicant" onSelect={() => onSwitchToRecruiter()} />
          <div className="flex flex-col gap-1.5">
            <h1 id="auth-title" className="m-0 font-display font-bold text-[28px] tracking-[-0.02em] text-slate-900">
              {registering ? 'Buat Akun Pelamar' : 'Masuk Akun Pelamar'}
            </h1>
            <p className="m-0 text-[15px] leading-relaxed text-slate-600">
              Untuk melamar, masuk atau buat akun dulu. Lamaran yang Anda kirim tercatat di &quot;Lamaran Saya&quot; dan
              tahapnya bisa dipantau.
            </p>
          </div>

          <form onSubmit={handleSubmit} noValidate className="flex flex-col gap-[18px]">
            {registering && (
              <div>
                <label htmlFor="ap-name" className="field-label">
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
                  className="field"
                />
                <FieldError id="ap-name-error" message={shown('name')} />
              </div>
            )}

            <div>
              <label htmlFor="ap-email" className="field-label">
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
                className="field"
              />
              <FieldError id="ap-email-error" message={shown('email')} />
            </div>

            <div>
              <label htmlFor="ap-password" className="field-label">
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
                className="field"
              />
              <FieldError id="ap-password-error" message={shown('password')} />
              {registering && (
                <div className="mt-2.5 flex flex-col gap-2">
                  <div aria-hidden="true" className="h-1.5 rounded-full bg-slate-200 overflow-hidden">
                    <div
                      className="h-full rounded-full"
                      style={{
                        width: `${meter.width}%`,
                        background: meter.color,
                        transition: 'width .45s cubic-bezier(.2,.7,.2,1), background-color .3s',
                      }}
                    />
                  </div>
                  <p className={`m-0 text-[13px] font-semibold ${meter.text}`}>{meter.label}</p>
                  <ul id="ap-password-rules" aria-label="Syarat kata sandi" className="list-none m-0 p-0 flex flex-col gap-1.5">
                    {PASSWORD_RULES.map((rule) => {
                      const ok = rule.test(password);
                      return (
                        <li
                          key={rule.label}
                          className={`flex items-center gap-2 text-sm transition-colors ${
                            ok ? 'pop text-emerald-700' : shown('password') ? 'text-red-700' : 'text-slate-600'
                          }`}
                        >
                          <span className="w-5 h-5 flex items-center justify-center">
                            {ok ? (
                              <Check className="w-4 h-4" strokeWidth={2.6} aria-hidden="true" />
                            ) : (
                              <Circle className="w-2 h-2 fill-current" aria-hidden="true" />
                            )}
                          </span>
                          <span>{rule.label}</span>
                          <span className="sr-only">{ok ? '(terpenuhi)' : '(belum)'}</span>
                        </li>
                      );
                    })}
                  </ul>
                </div>
              )}
            </div>

            {registering && (
              <div>
                <label htmlFor="ap-confirm" className="field-label">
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
                  className="field"
                />
                <FieldError id="ap-confirm-error" message={shown('confirm')} />
                {!shown('confirm') && confirm && confirm === password && (
                  <p className="pop mt-1.5 flex items-center gap-1.5 text-sm text-emerald-700">
                    <Check className="w-4 h-4" aria-hidden="true" />
                    <span>Kata sandi sama</span>
                  </p>
                )}
              </div>
            )}

            {registering && (
              <div>
                <label
                  htmlFor="ap-consent"
                  className={`flex items-start gap-3 p-4 rounded-xl border bg-white text-sm leading-relaxed text-slate-700 cursor-pointer ${
                    shown('consent') ? 'border-red-600' : 'border-slate-200'
                  }`}
                >
                  <input
                    id="ap-consent"
                    ref={consentRef}
                    type="checkbox"
                    checked={consent}
                    onChange={(e) => setConsent(e.target.checked)}
                    aria-invalid={!!shown('consent') || undefined}
                    aria-describedby={shown('consent') ? 'ap-consent-error' : undefined}
                    className="mt-0.5 w-[18px] h-[18px] flex-shrink-0 accent-accent"
                  />
                  <span>{CONSENT_TEXT}</span>
                </label>
                <FieldError id="ap-consent-error" message={shown('consent')} />
              </div>
            )}

            {serverError && (
              <p role="alert" className="m-0 p-3.5 rounded-xl bg-red-50 border border-red-200 text-[15px] text-red-700">
                {serverError}
              </p>
            )}

            <button type="submit" disabled={busy} className="btn btn-primary btn-lg w-full">
              {busy ? 'Memeriksa…' : registering ? 'Buat Akun' : 'Masuk'}
            </button>
          </form>

          <div className="flex flex-wrap items-center justify-between gap-3 text-[15px]">
            <button type="button" onClick={switchMode} className="min-h-[44px] font-semibold text-accent underline underline-offset-2">
              {registering ? 'Sudah punya akun? Masuk' : 'Belum punya akun? Daftar'}
            </button>
            <button type="button" onClick={onCancel} className="min-h-[44px] px-2 text-slate-600 hover:text-slate-900">
              Kembali
            </button>
          </div>
        </div>
      </main>
    </div>
  );
};
