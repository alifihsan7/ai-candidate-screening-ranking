# Serah terima, 18 November 2026

Status di branch `redesign-ui` (commit terakhir fitur: `c009bad`), sudah ter-push ke origin dan ter-deploy di production (port 8000, publik lewat Cloudflare Tunnel di https://rekrutmen-tig.alifihsan.my.id). Branch ini belum digabung ke `main`.

## Yang sudah jalan

| Bagian | Keterangan |
| :--- | :--- |
| Penilaian kandidat | Jev (TypeSafe) memberi semua angka: skor akhir, 4 subskor, tier kampus, dan penilaian tiap kompetensi. Lowongan program dinilai per opsi dengan prioritas dan fallback 85%; opsi utama juga mendapat 4 subskor sebagai rincian |
| Status fresh graduate | Centang di formulir dikirim ke Jev sebagai `lulusan_baru` |
| Penjelasan untuk HR | Ringkasan, kelebihan, dan kekurangan ditulis Gemini 3.8 Flash dari temuan Jev, lalu dicek: tanpa kontak, tanpa data Rule Bagian 5, dan setiap angka harus ada di data. Bila gagal, dipakai kalimat susunan kode |
| Pembacaan CV | Docling (+ OCR Tesseract untuk CV gambar). Gemini menyusun isian dari bagian CV tanpa nama dan kontak, dan setiap nilai wajib ada di teks CV. Bila Gemini gagal, dipakai pembaca kode. Ada pengaman: selama 2 menit setelah Gemini timeout, ekstraksi langsung memakai pembaca kode |
| Data pribadi | Hanya data dari daftar izin yang dikirim ke Jev/Gemini. Kontak dienkripsi di database, dan setiap pembukaan kontak oleh HR dicatat |
| Login | Satu peran, HR (peran admin digabung, breakdown 2.4); login Recruiter pakai email, sandi minimal 8 karakter; akun dibuat lewat `python -m src.cli create-user`. Akun production memakai sandi sederhana, sebaiknya diganti yang kuat karena situs terbuka di internet |
| Formulir lamaran | Di Detail Kandidat, tombol "Buka formulir" membuka pop up berisi formulir lengkap seperti dikirim pelamar. Data Diri & Kontak memakai label dan urutan yang sama dengan formulir pelamar; setiap pembukaan dicatat. Rute `GET /dossiers/{id}/form`; breakdown 1.5e |
| Jejak penalaran Jev | Panel di Detail Kandidat menampilkan jawaban Jev per kriteria (skor, keyakinan, sebaran). Rute `GET /dossiers/{id}/assessment`, logika di `src/screening/trace.py`; breakdown 1.5d |
| Tampilan pelamar | Pelamar bisa membuka "Lihat detail" lowongan. Bobot dan tier kampus disembunyikan dari API publik (breakdown 1.7). Logo kembali ke portal masing-masing; formulir dikosongkan setelah lamaran terkirim |
| Portal | Halaman depan (`/`) memilih portal pelamar (`/lamar`) atau Recruiter (`/recruiter`, `/recruiter/lowongan`); kedua portal tidak saling menautkan. Pelamar wajib punya akun untuk membaca CV dan mengirim lamaran; akunnya terpisah dari akun HR. Di "Lamaran Saya" pelamar hanya melihat posisi dan tahap, tanpa skor |
| Kelola lowongan | Bobot wajib 100%, tier kampus, opsi program, buka/tutup, dan daftar kampus. Dibuka akun HR |
| Tampilan | Bahasa umum, tanpa klaim keliru; sudah diaudit dengan panduan antislop |

## Setting production (`.env`, isi tidak di-commit)

`TYPESAFE_API_KEY`, `DATABASE_URL`, `PII_ENCRYPTION_KEY`, `NARRATOR_BASE_URL=http://127.0.0.1:20128/v1` (9router lokal), `NARRATOR_MODEL=ag/gemini-3.8-flash`, `CV_EXTRACTOR_MODEL=ag/gemini-3.8-flash-low`. `JEV_MODEL` sengaja kosong (memakai `jev-latest`).

## Perlu perhatian

- **9router sering tidak menjawab** (terakhir 18 November, timeout terus). Gemini lewat 9router memakai akun Antigravity, bukan API resmi. Untuk pindah ke API resmi, ganti `NARRATOR_BASE_URL` ke `https://generativelanguage.googleapis.com/v1beta/openai`, `NARRATOR_MODEL` ke `gemini-3.8-flash`, isi `NARRATOR_API_KEY`, lalu restart.
- **K-06**: izin mengirim data kandidat ke TypeSafe belum diputuskan. Penilaian selalu memakai Jev (mesin rumus lama sudah dihapus), jadi tidak ada cadangan bila izin ini ditolak. `SCORING_ENGINE` di `.env` tidak dibaca lagi dan boleh dihapus.
- **K-10**: penyedia AI generatif dan izin datanya belum diputuskan.
- **Pengecualian uji, 19 November 2026**: atas keputusan pemilik, 19 CV pelamar nyata di `cv_uji/` (tidak di-commit) dikirim ke Gemini lewat 9router untuk mengukur mutu ekstraksi (`scripts/cv_eval_ai.py`), menyimpang dari aturan "uji ke layanan luar hanya dengan data sintetis". Yang dikirim sama seperti production: teks tersaring tanpa nama, kontak, alamat, usia, dan baris data terlarang. Hasil (kode → Gemini, total 19 CV): pengalaman 70 → 101, pengalaman tanpa perusahaan 27 → 2, pengalaman beruraian 50 → 91, proyek 0 → 55; pendidikan lengkap sama. Satu CV gagal sementara di percobaan pertama (berhasil saat diulang). Uji dengan data asli berikutnya tetap butuh keputusan pemilik.
- **Akun pelamar**: nama di tabel `applicants` disimpan tanpa enkripsi (email hanya sidik HMAC, sandi di-hash). Sengaja dibiarkan dulu; enkripsi dengan `PII_ENCRYPTION_KEY` dikerjakan bersama cadangan database. Akun belum punya reset sandi, hapus akun, atau masa simpan.

## Sisa pekerjaan

Belum dikerjakan, menunggu persetujuan pemilik:

| Pekerjaan | Catatan |
| :--- | :--- |
| Cek manual pop up formulir, "Lihat detail" lowongan, dan halaman login di browser | Belum dilihat di production |
| Verifikasi perbaikan nama "Hubungi Bandung" dengan CV nyata atau sintetis | Perbaikannya heuristik (`NOT_NAME_WORDS` di `src/ingestion/extractor.py`), belum diuji ke CV pemilik |
| Kolom "Deskripsi pekerjaan" teks bebas di lowongan | Perlu migrasi, form Recruiter, tampil di detail pelamar; tidak dikirim ke Jev |
| Rapikan sebutan UU PDP di komentar dan docstring | Rule asli (`docs/spec/RULE_SCREENING_CV_TIG.md`) tidak membahasnya |
| Tandai spek lama `docs/spec/01_TIG_RECRUITMENT_SPEC.md` usang, tambah rujukan Rule md di CLAUDE.md, audit ulang breakdown terhadap Rule asli | Spek lama dinyatakan tidak berlaku oleh pemilik |
| Matikan `/docs` publik dan ganti sandi Recruiter dengan yang kuat | Situs sekarang terbuka di internet |

Pekerjaan lama:

| Pekerjaan | Butuh keputusan? |
| :--- | :--- |
| Impor daftar kampus resmi (baru 45 kampus) | Menunggu file daftar kampus |
| Gabungkan branch ke `main` lewat PR | Ya |
| Cadangan database, masa simpan data, kelola akun lewat web | Ya |
| Tinjau teks persetujuan pelamar (`frontend/src/utils/consent.ts`, versi 2026-11-18.2). Teks ini draf, belum diperiksa tim hukum; bila diubah, naikkan versinya di situ dan di `CONSENT_VERSION` (`src/applicants/routes.py`) | Ya |
| E2E belum bisa dijalankan ulang di database yang sama (data tes bentrok) | Tidak |
