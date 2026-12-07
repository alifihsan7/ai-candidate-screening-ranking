import React, { useEffect, useState } from 'react';
import { Check, Copy, Download, ExternalLink, FileText, Mail, MessageCircle } from 'lucide-react';
import type { ApplicationFormView } from '../../types';
import { cvDownloadUrl, fetchApplicationForm, fetchMyApplicationForm } from '../../services/api';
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

function formatSize(bytes: number): string {
  return bytes >= 1024 * 1024 ? `${(bytes / (1024 * 1024)).toFixed(1)} MB` : `${Math.max(1, Math.round(bytes / 1024))} KB`;
}

/**
 * Formulir lamaran lengkap seperti yang dikirim pelamar. Untuk Recruiter, membukanya dicatat.
 * Pelamar membuka formulirnya sendiri dengan mode `applicant`: hanya baca, tanpa tombol salin.
 */
export const ApplicationFormPanel: React.FC<{ applicationId: string; mode?: 'recruiter' | 'applicant' }> = ({
  applicationId,
  mode = 'recruiter',
}) => {
  const ownForm = mode === 'applicant';
  const [form, setForm] = useState<ApplicationFormView | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let alive = true;
    (ownForm ? fetchMyApplicationForm : fetchApplicationForm)(applicationId)
      .then((f) => alive && setForm(f))
      .catch((e: unknown) => alive && setError(e instanceof Error ? e.message : 'Gagal membuka formulir lamaran'));
    return () => {
      alive = false;
    };
  }, [applicationId, ownForm]);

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
      <Group title="Berkas CV">
        {form.cv ? (
          <div className={`${box} flex items-center justify-between gap-3`}>
            <span className="flex items-center gap-3 min-w-0">
              <FileText aria-hidden="true" className="w-5 h-5 text-slate-600 flex-shrink-0" />
              <span className="min-w-0">
                <span className="block text-[15px] font-semibold text-slate-900 break-all">{form.cv.filename}</span>
                <span className="block text-[13px] text-slate-600">{formatSize(form.cv.size_bytes)}</span>
              </span>
            </span>
            <span className="flex gap-2 flex-shrink-0">
              {form.cv.content_type === 'application/pdf' && (
                <a href={cvDownloadUrl(mode, applicationId, true)} target="_blank" rel="noreferrer" className="btn btn-secondary">
                  <ExternalLink aria-hidden="true" className="w-4 h-4" />
                  <span>Lihat</span>
                </a>
              )}
              <a href={cvDownloadUrl(mode, applicationId)} download className="btn btn-secondary">
                <Download aria-hidden="true" className="w-4 h-4" />
                <span>Unduh</span>
              </a>
            </span>
          </div>
        ) : (
          <p className="m-0 text-sm text-slate-600">Tidak ada CV yang tersimpan untuk lamaran ini.</p>
        )}
      </Group>

      <Group title="Data Diri & Kontak">
        {c ? (
          <dl className="m-0 grid gap-3 sm:grid-cols-2">
            <Field label="Nama Lengkap">{c.full_name}</Field>
            <div className={box}>
              <dt className="text-[13px] text-slate-600">Alamat Email Aktif</dt>
              <dd className="m-0 flex items-center justify-between gap-2">
                <span className="font-semibold text-slate-900 break-all">{c.email_address}</span>
                {!ownForm && (
                  <span className="flex items-center">
                    <CopyButton value={c.email_address} label="Salin email" />
                    <a href={`mailto:${c.email_address}`} className={iconBtn} title="Kirim email" aria-label="Kirim email">
                      <Mail aria-hidden="true" className="w-4 h-4" />
                    </a>
                  </span>
                )}
              </dd>
            </div>
            <div className={box}>
              <dt className="text-[13px] text-slate-600">Nomor WhatsApp / HP</dt>
              <dd className="m-0 flex items-center justify-between gap-2">
                <span className="font-semibold text-blue-700 font-mono break-all">{c.phone_number}</span>
                {!ownForm && (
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
                )}
              </dd>
            </div>
            <Field label="Kota / Domisili Saat Ini">{form.preference.current_domicile || '-'}</Field>
            <div className={`${box} sm:col-span-2`}>
              <dt className="text-[13px] text-slate-600">Tautan Profil & Portofolio</dt>
              <dd className="m-0">
                {c.social_media_links?.length ? (
                  <ul className="list-none m-0 p-0 flex flex-col gap-1">
                    {c.social_media_links.map((link) => (
                      <li key={link} className="min-w-0">
                        {/^https?:\/\//i.test(link) ? (
                          <a
                            href={link}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="inline-flex items-center gap-1.5 text-[15px] font-semibold text-blue-700 hover:underline break-all"
                          >
                            <span>{link.replace(/^https?:\/\/(www\.)?/i, '')}</span>
                            <ExternalLink aria-hidden="true" className="w-3.5 h-3.5 flex-shrink-0" />
                          </a>
                        ) : (
                          <span className="text-[15px] font-semibold text-slate-900 break-all">{link}</span>
                        )}
                      </li>
                    ))}
                  </ul>
                ) : (
                  <span className="text-[15px] font-semibold text-slate-900">-</span>
                )}
              </dd>
            </div>
          </dl>
        ) : (
          <p className="m-0 text-sm text-slate-600">Data diri pelamar tidak ditemukan.</p>
        )}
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
                {l.test_type === 'OTHER' ? l.test_name || 'Sertifikasi lainnya' : l.test_type.replace('_', ' ')}:{' '}
                {[l.score, l.level].filter((v) => v !== null && v !== undefined && v !== '').join(' / ')}
                {l.certificate_year ? ` (${l.certificate_year})` : ''}
              </li>
            ))}
          </ul>
        </Group>
      )}

      <Group title="Preferensi">
        <dl className="m-0 grid gap-3 sm:grid-cols-2">
          <Field label="Gaji yang diharapkan">
            {form.preference.expected_salary ? formatRupiah(form.preference.expected_salary) : '-'}
          </Field>
          <Field label="Bersedia relokasi / ditempatkan">{form.preference.willing_to_relocate ? 'Ya' : 'Tidak'}</Field>
        </dl>
      </Group>
    </div>
  );
};
