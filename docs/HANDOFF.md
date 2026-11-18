# Serah terima, 18 November 2026

Status di branch `claude/sleepy-goldberg-nghh76`, yang sudah ter-deploy di production (port 8000). Branch ini belum digabung ke `main`.

## Yang sudah jalan

| Bagian | Keterangan |
| :--- | :--- |
| Penilaian kandidat | Jev (TypeSafe) memberi semua angka: skor akhir, 4 subskor, tier kampus, dan penilaian tiap kompetensi. Lowongan program dinilai per opsi dengan prioritas dan fallback 85%; opsi utama juga mendapat 4 subskor sebagai rincian |
| Status fresh graduate | Centang di formulir dikirim ke Jev sebagai `lulusan_baru` |
| Penjelasan untuk HR | Ringkasan, kelebihan, dan kekurangan ditulis Gemini 3.8 Flash dari temuan Jev, lalu dicek: tanpa kontak, tanpa data Rule Bagian 5, dan setiap angka harus ada di data. Bila gagal, dipakai kalimat susunan kode |
| Pembacaan CV | Docling (+ OCR Tesseract untuk CV gambar). Gemini menyusun isian dari bagian CV tanpa nama dan kontak, dan setiap nilai wajib ada di teks CV. Bila Gemini gagal, dipakai pembaca kode. Ada pengaman: selama 2 menit setelah Gemini timeout, ekstraksi langsung memakai pembaca kode |
| Data pribadi | Hanya data dari daftar izin yang dikirim ke Jev/Gemini. Kontak dienkripsi di database, dan setiap pembukaan kontak oleh HR dicatat |
| Login | Satu peran, HR (peran admin digabung, breakdown 2.4); akun dibuat lewat `python -m src.cli create-user` |
| Portal | Halaman depan (`/`) memilih portal pelamar (`/lamar`) atau Recruiter (`/recruiter`, `/recruiter/lowongan`); kedua portal tidak saling menautkan. Pelamar wajib punya akun untuk membaca CV dan mengirim lamaran; akunnya terpisah dari akun HR. Di "Lamaran Saya" pelamar hanya melihat posisi dan tahap, tanpa skor |
| Kelola lowongan | Bobot wajib 100%, tier kampus, opsi program, buka/tutup, dan daftar kampus. Dibuka akun HR |
| Tampilan | Bahasa umum, tanpa klaim keliru; sudah diaudit dengan panduan antislop |

## Setting production (`.env`, isi tidak di-commit)

`TYPESAFE_API_KEY`, `SCORING_ENGINE=jev`, `DATABASE_URL`, `PII_ENCRYPTION_KEY`, `NARRATOR_BASE_URL=http://127.0.0.1:20128/v1` (9router lokal), `NARRATOR_MODEL=ag/gemini-3.8-flash`, `CV_EXTRACTOR_MODEL=ag/gemini-3.8-flash-low`. `JEV_MODEL` sengaja kosong (memakai `jev-latest`).

## Perlu perhatian

- **9router sering tidak menjawab** (terakhir 18 November, timeout terus). Gemini lewat 9router memakai akun Antigravity, bukan API resmi. Untuk pindah ke API resmi, ganti `NARRATOR_BASE_URL` ke `https://generativelanguage.googleapis.com/v1beta/openai`, `NARRATOR_MODEL` ke `gemini-3.8-flash`, isi `NARRATOR_API_KEY`, lalu restart.
- **K-06**: izin mengirim data kandidat ke TypeSafe belum diputuskan.
- **K-10**: penyedia AI generatif dan izin datanya belum diputuskan.
- **Akun pelamar**: nama di tabel `applicants` disimpan tanpa enkripsi (email hanya sidik HMAC, sandi di-hash). Sengaja dibiarkan dulu; enkripsi dengan `PII_ENCRYPTION_KEY` dikerjakan bersama cadangan database. Akun belum punya reset sandi, hapus akun, atau masa simpan.

## Sisa pekerjaan

| Pekerjaan | Butuh keputusan? |
| :--- | :--- |
| Label pendidikan "D4/S1" menjadi "S1" dan hapus S3 | Ya: lulusan D4 jadi tidak punya pilihan |
| Impor daftar kampus resmi (baru 45 kampus) | Menunggu file daftar kampus |
| Hapus mesin penilaian lama (`SCORING_ENGINE` selain `jev`) | Ya, bergantung pada K-06 |
| Gabungkan branch ke `main` lewat PR | Ya |
| Cadangan database, masa simpan data, kelola akun lewat web | Ya |
| Tinjau teks persetujuan pelamar (`frontend/src/utils/consent.ts`, versi 2026-11-18.2). Teks ini draf, belum diperiksa tim hukum; bila diubah, naikkan versinya di situ dan di `CONSENT_VERSION` (`src/applicants/routes.py`) | Ya |
| E2E belum bisa dijalankan ulang di database yang sama (data tes bentrok) | Tidak |
