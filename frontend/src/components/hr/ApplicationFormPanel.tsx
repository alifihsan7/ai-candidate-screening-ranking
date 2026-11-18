import React, { useEffect, useState } from 'react';
import { Check, Copy, Eye, EyeOff, Mail, MessageCircle } from 'lucide-react';
import type { ApplicationFormView, FormSensitiveData } from '../../types';
import { fetchApplicationForm, fetchFormSensitive } from '../../services/api';
import { formatDurationMonths, formatRupiah } from '../../utils/formatters';

const iconBtn = 'w-10 h-10 rounded-lg flex items-center justify-center text-slate-600 hover:text-slate-900 hover:bg-slate-100';
const box = 'p-3.5 rounded-xl bg-slate-50 border border-slate-200';

const Group: React.FC<{ title: string; children: React.ReactNode }> = ({ title, children }) => (
  <div className="flex flex-col gap-3">
    <h3 className="m-0 text-[15px] font-bold text-slate-900">{title}</h3>
    {children}
  </div>
);

const Field: React.FC<{ label: string; children: React.ReactNode }> = ({ label, children }) => (
  <div className={box}>
    <dt className="text-[13px] text-slate-600">{label}</dt>
    <dd className="m-0 text-[15px] font-semibold text-slate-900 break-words">{children}</dd>
  </div>
);

const CopyButton: React.FC<{ value: string; label: string }> = ({ value, label }) => {
  const [done, setDone] = useState(false);
  return (
    <button
      type="button"
      className={iconBtn}
      title={label}
      aria-label={label}
      onClick={() => {
        navigator.clipboard.writeText(value);
        setDone(true);
        setTimeout(() => setDone(false), 2000);
      }}
    >
      {done ? <Check aria-hidden="true" className="w-4 h-4 text-emerald-700" /> : <Copy aria-hidden="true" className="w-4 h-4" />}
    </button>
  );
};

function period(e: ApplicationFormView['experiences'][number]): string {
  if (!e.start_year) return '';
  const start = `${e.start_month ? `${e.start_month}/` : ''}${e.start_year}`;
  const end = e.is_current ? 'sekarang' : e.end_year ? `${e.end_month ? `${e.end_month}/` : ''}${e.end_year}` : '';
  return end ? `${start} sampai ${end}` : start;
}

/** Formulir lamaran lengkap seperti yang dikirim pelamar. Data sensitif tersembunyi sampai dibuka. */
export const ApplicationFormPanel: React.FC<{ applicationId: string }> = ({ applicationId }) => {
  const [form, setForm] = useState<ApplicationFormView | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [sensitive, setSensitive] = useState<FormSensitiveData | null>(null);
  const [sensitiveShown, setSensitiveShown] = useState(false);
  const [sensitiveBusy, setSensitiveBusy] = useState(false);
  const [sensitiveError, setSensitiveError] = useState<string | null>(null);

  useEffect(() => {
    let alive = true;
    fetchApplicationForm(applicationId)
      .then((f) => alive && setForm(f))
      .catch((e: unknown) => alive && setError(e instanceof Error ? e.message : 'Gagal membuka formulir lamaran'));
    return () => {
      alive = false;
    };
  }, [applicationId]);

  const revealSensitive = async () => {
    if (sensitive) {
      setSensitiveShown(true);
      return;
    }
    setSensitiveBusy(true);
    setSensitiveError(null);
    try {
      setSensitive(await fetchFormSensitive(applicationId));
      setSensitiveShown(true);
    } catch (e: unknown) {
      setSensitiveError(e instanceof Error ? e.message : 'Gagal membuka data sensitif');
    } finally {
      setSensitiveBusy(false);
    }
  };

  if (error) {
    return (
      <p role="alert" className="m-0 p-3.5 rounded-xl bg-red-50 border border-red-200 text-[15px] text-red-700">
        {error}
      </p>
    );
  }
  if (!form) return <p className="m-0 text-sm text-slate-600">Memuat formulir…</p>;

  const c = form.contact;
  return (
    <div className="flex flex-col gap-6">
      <Group title="Data diri">
        {c ? (
          <dl className="m-0 grid gap-3 sm:grid-cols-2">
            <Field label="Nama lengkap">{c.full_name}</Field>
            <div className={box}>
              <dt className="text-[13px] text-slate-600">Nomor HP / WhatsApp</dt>
              <dd className="m-0 flex items-center justify-between gap-2">
                <span className="font-semibold text-blue-700 font-mono break-all">{c.phone_number}</span>
                <span className="flex items-center">
                  <CopyButton value={c.phone_number} label="Salin nomor" />
                  {c.phone_number && (
                    <a
                      href={`https://wa.me/${c.phone_number.replace(/^0/, '62')}`}
                      target="_blank"
                      rel="noreferrer"
                      className={`${iconBtn} !text-emerald-700`}
                      title="Buka WhatsApp"
                      aria-label="Buka WhatsApp"
                    >
                      <MessageCircle aria-hidden="true" className="w-4 h-4" />
                    </a>
                  )}
                </span>
              </dd>
            </div>
            <div className={box}>
              <dt className="text-[13px] text-slate-600">Email</dt>
              <dd className="m-0 flex items-center justify-between gap-2">
                <span className="font-semibold text-slate-900 break-all">{c.email_address}</span>
                <span className="flex items-center">
                  <CopyButton value={c.email_address} label="Salin email" />
                  <a href={`mailto:${c.email_address}`} className={iconBtn} title="Kirim email" aria-label="Kirim email">
                    <Mail aria-hidden="true" className="w-4 h-4" />
                  </a>
                </span>
              </dd>
            </div>
            {c.social_media_links.length > 0 && (
              <Field label="Media sosial">
                <ul className="list-none m-0 p-0 flex flex-col gap-1">
                  {c.social_media_links.map((link) => (
                    <li key={link} className="break-all">{link}</li>
                  ))}
                </ul>
              </Field>
            )}
          </dl>
        ) : (
          <p className="m-0 text-sm text-slate-600">Data diri pelamar tidak ditemukan.</p>
        )}

        <div className="p-3.5 rounded-xl border border-dashed border-slate-300 flex flex-col gap-2.5">
          <p className="m-0 text-[13px] leading-normal text-slate-600">
            Tanggal lahir, jenis kelamin, dan agama tidak dipakai dalam penilaian. Datanya tersembunyi sampai dibuka,
            dan setiap pembukaan dicatat.
          </p>
          {sensitiveShown && sensitive ? (
            <>
              <dl className="m-0 grid gap-3 sm:grid-cols-3">
                <Field label="Tanggal lahir">{sensitive.birth_date || '-'}</Field>
                <Field label="Jenis kelamin">{sensitive.gender || '-'}</Field>
                <Field label="Agama">{sensitive.religion || '-'}</Field>
              </dl>
              <button type="button" onClick={() => setSensitiveShown(false)} className="btn btn-secondary self-start">
                <EyeOff aria-hidden="true" className="w-4 h-4" />
                <span>Sembunyikan</span>
              </button>
            </>
          ) : (
            <button type="button" onClick={revealSensitive} disabled={sensitiveBusy} className="btn btn-secondary self-start">
              <Eye aria-hidden="true" className="w-4 h-4" />
              <span>{sensitiveBusy ? 'Membuka…' : 'Tampilkan data sensitif'}</span>
            </button>
          )}
          {sensitiveError && <p className="m-0 text-sm text-red-700">{sensitiveError}</p>}
        </div>
      </Group>

      <Group title="Pendidikan">
        {form.is_fresh_graduate && <p className="m-0 text-sm text-slate-600">Menandai diri sebagai lulusan baru.</p>}
        <ul className="list-none m-0 p-0 flex flex-col gap-3">
          {form.educations.map((e, i) => (
            <li key={i} className={box}>
              <p className="m-0 font-semibold text-slate-900">{e.institution_name}</p>
              <p className="m-0 text-sm text-slate-700">
                {e.degree_level}
                {e.major ? `, ${e.major}` : ''}
                {e.gpa !== null ? `, IPK ${e.gpa}` : ''}
                {e.graduation_year ? `, lulus ${e.graduation_year}` : ''}
              </p>
            </li>
          ))}
        </ul>
      </Group>

      {form.experiences.length > 0 && (
        <Group title="Pengalaman kerja">
          <ul className="list-none m-0 p-0 flex flex-col gap-3">
            {form.experiences.map((e, i) => (
              <li key={i} className={box}>
                <p className="m-0 font-semibold text-slate-900">
                  {e.job_title} di {e.company_name}
                </p>
                <p className="m-0 text-sm text-slate-600">
                  {[period(e), e.duration_months ? formatDurationMonths(e.duration_months) : ''].filter(Boolean).join(' · ')}
                </p>
                {e.job_scope_description && (
                  <p className="m-0 mt-1.5 text-sm leading-relaxed text-slate-700 whitespace-pre-line">{e.job_scope_description}</p>
                )}
              </li>
            ))}
          </ul>
        </Group>
      )}

      {form.portfolios.length > 0 && (
        <Group title="Proyek">
          <ul className="list-none m-0 p-0 flex flex-col gap-3">
            {form.portfolios.map((p, i) => (
              <li key={i} className={box}>
                <p className="m-0 font-semibold text-slate-900">{p.project_name}</p>
                <p className="m-0 text-sm leading-relaxed text-slate-700 whitespace-pre-line">{p.role_description}</p>
                {p.technologies_used.length > 0 && (
                  <p className="m-0 mt-1 text-[13px] text-slate-600">Teknologi: {p.technologies_used.join(', ')}</p>
                )}
                {p.project_url && <p className="m-0 mt-1 text-[13px] text-blue-700 break-all">{p.project_url}</p>}
              </li>
            ))}
          </ul>
        </Group>
      )}

      <Group title="Keahlian">
        <ul className="list-none m-0 p-0 flex flex-wrap gap-2">
          {form.skills.map((s) => (
            <li key={s} className="px-2.5 py-1 rounded-lg bg-blue-50 text-blue-700 text-[13px] font-medium">
              {s}
            </li>
          ))}
        </ul>
      </Group>

      {form.languages.length > 0 && (
        <Group title="Kemampuan bahasa">
          <ul className="list-none m-0 p-0 flex flex-col gap-2 text-[15px] text-slate-800">
            {form.languages.map((l, i) => (
              <li key={i}>
                {l.test_type.replace('_', ' ')}: {l.score}
                {l.certificate_year ? ` (${l.certificate_year})` : ''}
              </li>
            ))}
          </ul>
        </Group>
      )}

      <Group title="Preferensi">
        <dl className="m-0 grid gap-3 sm:grid-cols-3">
          <Field label="Gaji yang diharapkan">
            {form.preference.expected_salary ? formatRupiah(form.preference.expected_salary) : '-'}
          </Field>
          <Field label="Domisili">{form.preference.current_domicile || '-'}</Field>
          <Field label="Bersedia relokasi / ditempatkan">{form.preference.willing_to_relocate ? 'Ya' : 'Tidak'}</Field>
        </dl>
      </Group>
    </div>
  );
};
