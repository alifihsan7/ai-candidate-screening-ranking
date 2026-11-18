# Aturan kerja proyek

Screening dan ranking kandidat untuk Rekrutmen TIG. Acuan utama: `docs/audit/BREAKDOWN_RULE_SCREENING.md`, yaitu Rule Screening CV - TIG per poin beserta keputusan pemilik produk di atasnya. Detail teknisnya ada di `docs/prd/PRD_SCREENING_JEV.md`. Status terakhir pekerjaan ada di `docs/HANDOFF.md`.

## Cara kerja dengan pemilik repo

- Pakai bahasa Indonesia santai (gw/lo).
- Commit tanpa baris `Co-Authored-By` atau atribusi apa pun.
- Push, deploy, dan perubahan `.env` production hanya setelah pemilik menyetujui.
- Ikuti breakdown persis. Setiap perubahan perilaku dicatat di breakdown (baris dan statusnya), dan alasan penyimpangan ditulis di PRD.
- Tampilan memakai bahasa umum, bukan istilah teknis atau asing (misalnya "Detail Kandidat", bukan "Dossier"). Pengecualian dari pemilik: peran internal tampil sebagai "Recruiter". Di kode dan database namanya tetap `hr`.
- Data CV tidak boleh dikarang (G-02). Kolom yang tidak ditemukan dibiarkan kosong.

## Production

- Layanan `candidate-screening` (systemd) jalan langsung dari folder ini di port 8000, dan membaca `.env` di folder ini.
- `npm run build` di `frontend/` langsung mengubah tampilan production, karena production membaca `frontend/dist`. Jangan build perubahan yang belum disetujui.
- Deploy: `cd frontend && npm run build`, lalu `sudo systemctl restart candidate-screening`.
- Database production: PostgreSQL `candidate_screening` (socket lokal). Data pribadi dienkripsi dengan `PII_ENCRYPTION_KEY`.
- Rahasia hanya ada di `.env` (tidak di-commit). Jangan tampilkan isinya.

## Tes

- Python: `.venv/bin/python -m pytest -q`
- Tes PostgreSQL: `TEST_DATABASE_URL=postgresql:///candidate_screening_test .venv/bin/python -m pytest -q tests/test_postgres_storage.py`
- Frontend: `cd frontend && npx tsc --noEmit -p . && npx oxlint src`
- E2E jangan dijalankan ke production. Jalankan server uji `uvicorn tests.e2e_app:app` (aplikasi dengan Jev tiruan) di port 8010 dengan database `candidate_screening_test` yang dikosongkan, buat akun `hr.e2e@contoh.test` (sandi `sandi-e2e-panjang`) lewat `python -m src.cli create-user --password-stdin`, lalu jalankan `E2E_BASE_URL=http://127.0.0.1:8010 npx playwright test`. Tes e2e hanya lolos di database yang masih bersih.
- Uji ke layanan luar (Jev, Gemini) hanya dengan data sintetis. Hapus data uji dari database production setelah selesai.
