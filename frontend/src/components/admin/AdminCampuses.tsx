import React, { useEffect, useMemo, useState } from 'react';
import { Plus, Upload, Pencil } from 'lucide-react';
import { fetchAdminCampuses, importCampuses, saveCampus, type Campus } from '../../services/api';

const inputClass =
  'field';
const labelClass = 'field-label';

interface EditState {
  id?: number;
  name: string;
  aliases: string;
  kode_pt: string;
  is_active: boolean;
}

const EMPTY_EDIT: EditState = { name: '', aliases: '', kode_pt: '', is_active: true };

export const AdminCampuses: React.FC = () => {
  const [campuses, setCampuses] = useState<Campus[]>([]);
  const [filter, setFilter] = useState('');
  const [edit, setEdit] = useState<EditState | null>(null);
  const [message, setMessage] = useState<{ ok: boolean; text: string } | null>(null);
  const [csv, setCsv] = useState('');
  const [busy, setBusy] = useState(false);

  const reload = async () => setCampuses(await fetchAdminCampuses());

  useEffect(() => {
    let cancelled = false;
    fetchAdminCampuses()
      .then((data) => {
        if (!cancelled) setCampuses(data);
      })
      .catch((err: unknown) => {
        if (!cancelled) setMessage({ ok: false, text: err instanceof Error ? err.message : 'Gagal memuat.' });
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const shown = useMemo(() => {
    const q = filter.trim().toLowerCase();
    if (!q) return campuses;
    return campuses.filter(
      (c) =>
        c.name.toLowerCase().includes(q) ||
        c.aliases.some((a) => a.toLowerCase().includes(q)) ||
        (c.kode_pt ?? '').includes(q)
    );
  }, [campuses, filter]);

  const submitEdit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!edit) return;
    setBusy(true);
    try {
      const saved = await saveCampus(
        {
          name: edit.name,
          aliases: edit.aliases.split(/[;,]/).map((a) => a.trim()).filter(Boolean),
          kode_pt: edit.kode_pt.trim() || null,
          is_active: edit.is_active,
        },
        edit.id
      );
      setMessage({ ok: true, text: `${saved.name} disimpan.` });
      setEdit(null);
      await reload();
    } catch (err: unknown) {
      setMessage({ ok: false, text: err instanceof Error ? err.message : 'Gagal menyimpan.' });
    } finally {
      setBusy(false);
    }
  };

  const runImport = async () => {
    setBusy(true);
    try {
      const res = await importCampuses(csv);
      setMessage({ ok: true, text: `Impor selesai: ${res.added} kampus baru, ${res.updated} diperbarui.` });
      setCsv('');
      await reload();
    } catch (err: unknown) {
      setMessage({ ok: false, text: err instanceof Error ? err.message : 'Gagal mengimpor.' });
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="rv d2 card card-raised p-5 sm:p-7 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="m-0 font-display text-[26px] sm:text-[30px] font-extrabold tracking-[-0.02em] text-[#0F172A]">Daftar Kampus</h1>
          <p className="text-sm text-[#475569]">
            Daftar kampus dan singkatannya untuk saran isian formulir. Daftar ini tidak memuat tier (Rule Screening
            Bagian 4); tier diatur per lowongan.
          </p>
        </div>
        <button
          type="button"
          onClick={() => {
            setMessage(null);
            setEdit({ ...EMPTY_EDIT });
          }}
          className="btn btn-primary"
        >
          <Plus className="w-4 h-4" />
          <span>Tambah kampus</span>
        </button>
      </div>

      {message && (
        <p
          role={message.ok ? 'status' : 'alert'}
          className={`p-3 rounded-lg text-sm border ${
            message.ok ? 'bg-[#ECFDF5] border-[#A7F3D0] text-[#047857]' : 'bg-[#FEF2F2] border-[#FECACA] text-[#B91C1C]'
          }`}
        >
          {message.text}
        </p>
      )}

      {edit && (
        <form onSubmit={submitEdit} className="rv card card-raised p-5 sm:p-7 space-y-4">
          <h2 className="m-0 font-display text-lg font-bold text-[#0F172A]">{edit.id ? 'Ubah kampus' : 'Kampus baru'}</h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="md:col-span-2">
              <label htmlFor="cmp-name" className={labelClass}>Nama resmi *</label>
              <input id="cmp-name" required value={edit.name} onChange={(e) => setEdit({ ...edit, name: e.target.value })} className={inputClass} />
            </div>
            <div>
              <label htmlFor="cmp-code" className={labelClass}>Kode PT</label>
              <input id="cmp-code" value={edit.kode_pt} onChange={(e) => setEdit({ ...edit, kode_pt: e.target.value })} className={inputClass} />
            </div>
            <div className="md:col-span-2">
              <label htmlFor="cmp-aliases" className={labelClass}>Singkatan / nama lain (pisahkan dengan koma)</label>
              <input id="cmp-aliases" value={edit.aliases} onChange={(e) => setEdit({ ...edit, aliases: e.target.value })} placeholder="Contoh: UI, Univ Indonesia" className={inputClass} />
            </div>
            <label className="inline-flex items-center gap-2 text-sm font-semibold text-[#334155] self-end pb-2">
              <input type="checkbox" checked={edit.is_active} onChange={(e) => setEdit({ ...edit, is_active: e.target.checked })} className="w-4 h-4" />
              <span>Muncul sebagai saran</span>
            </label>
          </div>
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setEdit(null)} className="btn btn-secondary btn-sm">Batal</button>
            <button type="submit" disabled={busy} className="btn btn-primary btn-sm">Simpan</button>
          </div>
        </form>
      )}

      <details className="card p-5 sm:p-6">
        <summary className="text-[15px] font-bold text-[#0F172A] cursor-pointer">Impor dari CSV</summary>
        <div className="mt-3 space-y-3">
          <p className="text-sm text-[#475569]">
            Kolom: <code>kode_pt,nama,singkatan</code>. Singkatan lebih dari satu dipisah titik koma. Kampus dengan
            kode PT atau nama yang sama diperbarui, singkatan lamanya tetap dipertahankan.
          </p>
          <input
            type="file"
            accept=".csv,text/csv"
            aria-label="Pilih berkas CSV"
            onChange={async (e) => {
              const file = e.target.files?.[0];
              if (file) setCsv(await file.text());
            }}
            className="text-sm"
          />
          <textarea
            aria-label="Isi CSV"
            value={csv}
            onChange={(e) => setCsv(e.target.value)}
            rows={5}
            placeholder={'kode_pt,nama,singkatan\n001001,Universitas Contoh,UC;Univ Contoh'}
            className={`${inputClass} font-mono text-sm`}
          />
          <button
            type="button"
            disabled={busy || !csv.trim()}
            onClick={runImport}
            className="btn btn-primary btn-sm"
          >
            <Upload className="w-4 h-4" />
            <span>Impor</span>
          </button>
        </div>
      </details>

      <div className="space-y-2">
        <div className="flex items-center justify-between gap-3">
          <input
            aria-label="Cari kampus"
            value={filter}
            onChange={(e) => setFilter(e.target.value)}
            placeholder="Cari nama, singkatan, atau kode PT"
            className={`${inputClass} max-w-sm`}
          />
          <span className="text-sm font-mono text-[#475569]">{shown.length} dari {campuses.length} kampus</span>
        </div>
        <div className="overflow-x-auto card !rounded-[18px]">
          <table className="w-full text-left text-[15px]">
            <thead className="text-[13px] font-semibold text-[#475569] border-b border-[#E2E8F0]">
              <tr>
                <th scope="col" className="py-3.5 px-4 sm:px-5">Nama</th>
                <th scope="col" className="py-3.5 px-4 sm:px-5">Singkatan</th>
                <th scope="col" className="py-3.5 px-4 sm:px-5">Kode PT</th>
                <th scope="col" className="py-3.5 px-4 sm:px-5">Saran</th>
                <th scope="col" className="py-3.5 px-4 sm:px-5 text-right">Aksi</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#F1F5F9]">
              {shown.slice(0, 300).map((c) => (
                <tr key={c.id} className="hover:bg-[#F8FAFC] transition-colors">
                  <td className="py-2.5 px-4 text-[#0F172A]">{c.name}</td>
                  <td className="py-2.5 px-4 text-sm font-mono text-[#334155]">{c.aliases.join(', ')}</td>
                  <td className="py-2.5 px-4 text-sm font-mono text-[#334155]">{c.kode_pt ?? '—'}</td>
                  <td className="py-2.5 px-4 text-sm">{c.is_active ? 'Ya' : 'Tidak'}</td>
                  <td className="py-2.5 px-4 text-right">
                    <button
                      type="button"
                      aria-label={`Ubah ${c.name}`}
                      onClick={() => {
                        setMessage(null);
                        setEdit({ id: c.id, name: c.name, aliases: c.aliases.join(', '), kode_pt: c.kode_pt ?? '', is_active: c.is_active });
                      }}
                      className="btn btn-secondary btn-sm !min-h-[40px] !px-3"
                    >
                      <Pencil className="w-3.5 h-3.5" />
                      <span>Ubah</span>
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {shown.length > 300 && (
          <p className="text-sm text-[#475569]">Menampilkan 300 pertama; persempit dengan pencarian.</p>
        )}
      </div>
    </div>
  );
};
