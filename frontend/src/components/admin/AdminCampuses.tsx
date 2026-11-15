import React, { useEffect, useMemo, useState } from 'react';
import { Plus, Upload, Pencil } from 'lucide-react';
import { fetchAdminCampuses, importCampuses, saveCampus, type Campus } from '../../services/api';

const inputClass =
  'w-full px-3 py-2 rounded-lg bg-[#FCFDFC] border border-[#D5DFD9] text-sm text-[#13221C] focus:border-[#1B4938] outline-none';
const labelClass = 'block text-xs font-semibold text-[#2D4439] mb-1';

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
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-[#D5DFD9] pb-3">
        <div>
          <h1 className="text-xl font-bold text-[#13221C]">Master Kampus</h1>
          <p className="text-xs text-[#385145]">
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
          className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-[#1B4938] hover:bg-[#265B46] text-white text-xs font-bold"
        >
          <Plus className="w-4 h-4" />
          <span>Tambah kampus</span>
        </button>
      </div>

      {message && (
        <p
          role={message.ok ? 'status' : 'alert'}
          className={`p-3 rounded-lg text-xs border ${
            message.ok ? 'bg-[#EBF6EF] border-[#BBE5CD] text-[#124B2E]' : 'bg-[#FDEEEE] border-[#F2C4C4] text-[#8C1819]'
          }`}
        >
          {message.text}
        </p>
      )}

      {edit && (
        <form onSubmit={submitEdit} className="p-5 rounded-xl border border-[#D5DFD9] bg-[#FCFDFC] space-y-4">
          <h2 className="text-sm font-bold text-[#13221C]">{edit.id ? 'Ubah kampus' : 'Kampus baru'}</h2>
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
            <label className="inline-flex items-center gap-2 text-xs font-semibold text-[#2D4439] self-end pb-2">
              <input type="checkbox" checked={edit.is_active} onChange={(e) => setEdit({ ...edit, is_active: e.target.checked })} className="w-4 h-4" />
              <span>Muncul sebagai saran</span>
            </label>
          </div>
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setEdit(null)} className="px-4 py-2 rounded-lg bg-[#EBF1EE] text-[#2D4439] text-xs font-semibold">Batal</button>
            <button type="submit" disabled={busy} className="px-5 py-2 rounded-lg bg-[#1B4938] text-white text-xs font-bold disabled:opacity-50">Simpan</button>
          </div>
        </form>
      )}

      <details className="p-5 rounded-xl border border-[#D5DFD9] bg-[#FCFDFC]">
        <summary className="text-sm font-bold text-[#13221C] cursor-pointer">Impor dari CSV</summary>
        <div className="mt-3 space-y-3">
          <p className="text-xs text-[#385145]">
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
            className="text-xs"
          />
          <textarea
            aria-label="Isi CSV"
            value={csv}
            onChange={(e) => setCsv(e.target.value)}
            rows={5}
            placeholder={'kode_pt,nama,singkatan\n001001,Universitas Contoh,UC;Univ Contoh'}
            className={`${inputClass} font-mono text-xs`}
          />
          <button
            type="button"
            disabled={busy || !csv.trim()}
            onClick={runImport}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-[#1B4938] text-white text-xs font-bold disabled:opacity-50"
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
          <span className="text-xs font-mono text-[#385145]">{shown.length} dari {campuses.length} kampus</span>
        </div>
        <div className="overflow-x-auto rounded-xl border border-[#D5DFD9] bg-[#FCFDFC]">
          <table className="w-full text-left text-sm">
            <thead className="bg-[#EBF1EE] text-[11px] font-mono uppercase tracking-wider text-[#2D4439]">
              <tr>
                <th className="py-3 px-4">Nama</th>
                <th className="py-3 px-4">Singkatan</th>
                <th className="py-3 px-4">Kode PT</th>
                <th className="py-3 px-4">Saran</th>
                <th className="py-3 px-4 text-right">Aksi</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E2E9E5]">
              {shown.slice(0, 300).map((c) => (
                <tr key={c.id}>
                  <td className="py-2.5 px-4 text-[#13221C]">{c.name}</td>
                  <td className="py-2.5 px-4 text-xs font-mono text-[#2D4439]">{c.aliases.join(', ')}</td>
                  <td className="py-2.5 px-4 text-xs font-mono text-[#2D4439]">{c.kode_pt ?? '—'}</td>
                  <td className="py-2.5 px-4 text-xs">{c.is_active ? 'Ya' : 'Tidak'}</td>
                  <td className="py-2.5 px-4 text-right">
                    <button
                      type="button"
                      aria-label={`Ubah ${c.name}`}
                      onClick={() => {
                        setMessage(null);
                        setEdit({ id: c.id, name: c.name, aliases: c.aliases.join(', '), kode_pt: c.kode_pt ?? '', is_active: c.is_active });
                      }}
                      className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg border border-[#D5DFD9] text-xs font-semibold text-[#2D4439]"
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
          <p className="text-xs text-[#385145]">Menampilkan 300 pertama; persempit dengan pencarian.</p>
        )}
      </div>
    </div>
  );
};
