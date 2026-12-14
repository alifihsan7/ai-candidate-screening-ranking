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

`TYPESAFE_API_KEY`, `DATABASE_URL`, `PII_ENCRYPTION_KEY`, `LLM_BASE_URL=http://127.0.0.1:20128/v1` (9router lokal), `LLM_MODEL=ag/gemini-3.8-flash`, `CV_EXTRACTOR_MODEL=ag/gemini-3.8-flash-low`. `JEV_MODEL` sengaja kosong (memakai `jev-latest`).

Nama `NARRATOR_*` sudah diganti `LLM_*` (8 Desember 2026), di kode dan di `.env` production. Kode masih membaca nama lama sebagai cadangan. Cadangan `.env` sebelum penggantian ada di `~/env-backup/`. Contoh lengkap untuk pengembang ada di `.env.example`.

## Perlu perhatian

- **9router sering tidak menjawab** (terakhir 18 November, timeout terus). Gemini lewat 9router memakai akun Antigravity, bukan API resmi. Untuk pindah ke API resmi, ganti `LLM_BASE_URL` ke `https://generativelanguage.googleapis.com/v1beta/openai`, `LLM_MODEL` ke `gemini-3.8-flash`, isi `LLM_API_KEY`, lalu restart.
- **K-06**: izin mengirim data kandidat ke TypeSafe belum diputuskan. Penilaian selalu memakai Jev (mesin rumus lama sudah dihapus), jadi tidak ada cadangan bila izin ini ditolak. `SCORING_ENGINE` di `.env` tidak dibaca lagi dan boleh dihapus.
- **K-10**: penyedia AI generatif dan izin datanya belum diputuskan.
- **Pengecualian uji, 19 November 2026**: atas keputusan pemilik, 19 CV pelamar nyata di `cv_uji/` (tidak di-commit) dikirim ke Gemini lewat 9router untuk mengukur mutu ekstraksi (`scripts/cv_eval_ai.py`), menyimpang dari aturan "uji ke layanan luar hanya dengan data sintetis". Yang dikirim sama seperti production: teks tersaring tanpa nama, kontak, alamat, usia, dan baris data terlarang. Hasil (kode → Gemini, total 19 CV): pengalaman 70 → 101, pengalaman tanpa perusahaan 27 → 2, pengalaman beruraian 50 → 91, proyek 0 → 55; pendidikan lengkap sama. Satu CV gagal sementara di percobaan pertama (berhasil saat diulang). Uji dengan data asli berikutnya tetap butuh keputusan pemilik.
- **Uji UI production, 19 November 2026**: atas keputusan pemilik, 19 CV nyata yang sama dikirim lewat UI production ke lowongan `VAC-FF6802` dengan satu akun pelamar milik pemilik (formulir dinilai Jev/TypeSafe dan ditulis ringkasannya oleh Gemini; pengecualian K-06 untuk uji ini saja). Laporan di `cv_uji/Laporan_Uji_19CV_TIG.pdf` (tidak di-commit). Backup database sebelum uji: `cv_uji/backup_produksi_20261119_141645.dump`. Atas keputusan pemilik, 19 lamaran uji tetap disimpan di production (berisi nama dan kontak asli dari CV, terenkripsi); semua kandidat lain dihapus (5 lamaran lama lowongan itu, percobaan pertama CV 3531, dan 4 kandidat uji lama di Backend Developer dan Business Analyst, beserta penilaian, riwayat tahap, dan log aksesnya), sehingga production hanya berisi 19 kandidat uji (backup: `cv_uji/backup_produksi_20261119_144732_sebelum_hapus6.dump`).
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
| Tinjau teks persetujuan pelamar (`frontend/src/utils/consent.ts`, versi 2026-11-20.1). Teks ini draf, belum diperiksa tim hukum; bila diubah, naikkan versinya di situ dan di `CONSENT_VERSION` (`src/applicants/routes.py`) | Ya |
| E2E belum bisa dijalankan ulang di database yang sama (data tes bentrok) | Tidak |

## Lanjutan Codex — 19 November 2026 (perubahan lokal, belum deploy)

- Penelusuran 3553/3585 disimpan privat di `cv_uji/TELUSUR_SKOR_3553_3585.md`. Rekonstruksi masukan cocok dengan sidik kedua catatan Jev. Bukti backend 3553 masuk; perbedaan utama pada penilaian keahlian/akhir. Pada 3585 beberapa durasi membesar karena memakai rentang tahun.
- PDF pembanding tersedia di `data/Laporan_TIG_Tabel.pdf`: gaji Rp8 juta semua; IPK sesuai CV atau asumsi per entri. Pemilik meminta nilai uji itu dipertahankan; validasi formulir IPK/gaji tidak diubah. Acuan privat 19 CV di `cv_uji/acuan_testing_tabel_teman.json`.
- Formulir kedua sistem berbeda walau syarat sama: 3585 pada laporan teman hanya satu pendidikan/satu pengalaman dan domisili Bantul; sistem kita tiga/delapan dan Bandung. Jangan menyimpulkan mutu model dari skor total saja.
- Perubahan lokal: ekstraksi v3 mengutamakan tanggal rinci, menolak bulan karangan, tidak menganggap tahun saja sebagai Januari/Desember; kandidat melengkapi durasi kosong. Filter label peran murni dari skills di kedua jalur parser.
- Rubrik rule-v8: 5 label yang sama untuk akhir/subskor/opsi program, bonus dan fresh graduate eksplisit pada skor akhir, konteks pengalaman memuat kompetensi/kualifikasi. Skor tetap Jev, data dan skor lama tidak ditimpa.
- Uji sensitivitas skala sintetis disiapkan di `scripts/evaluate_rubric_scale.py`; tidak membaca CV atau database. Hasil privat lokal di `data/rubric_scale_synthetic.json`.

Validasi lanjutan: seluruh tes Python **220 lulus, 11 dilewati** (Docling opt-in dan PostgreSQL). Tidak ada perubahan frontend. Uji Jev nyata memakai tiga profil sintetis, dua pengulangan per skala (12 panggilan; model jawaban `jev-1.14.0`; total 27.724 token). Rata-rata skor:

| Profil sintetis | 10 label lama | 5 label baru |
| --- | ---: | ---: |
| Backend | 56,72 | 66,12 |
| Backend + testing | 65,44 | 74,25 |
| Tidak relevan | 18,84 | 22,75 |

Hanya label skala yang dibedakan; konteks rubrik sama. Urutan ketiga profil tetap. Sampel kecil ini mendukung adanya pengaruh skala, tetapi bukan bukti semua selisih skor 19 CV disebabkan skala. **19 CV nyata belum dinilai ulang**; tabel pembanding sudah dijadikan acuan IPK/gaji, belum menyalin seluruh input teman atau mengubah database production. Tidak ada deploy/restart/build frontend.


## Sertifikasi bahasa lainnya, 19 November 2026 (sudah di-deploy)

- Formulir pelamar, bagian Sertifikat Bahasa: pilihan "Sertifikasi Bahasa Lainnya" punya kolom Nama Sertifikasi (wajib), Skor (kalau ada), dan Level (kalau ada, misalnya N2 atau B2). Wajib mengisi skor atau level. TOEFL, IELTS, dan TOEIC tidak berubah. Baris breakdown 1.3b dan 1.3c; PRD bagian 2.
- Ke Jev terkirim `nama_tes`, `skor`, `level_tes` setelah disaring kontaknya, hanya bila terisi. Rubrik tetap rule-v8, jadi skor tidak bergeser. Detail Kandidat menampilkan nama dan hasilnya.
- Ekstraksi `ekstraksi-cv-v4`: Gemini mengisi sertifikasi bahasa lain dari CV dengan pengaman G-02 (nama dan hasil wajib tertulis di teks CV). Pembaca cadangan tanpa AI belum mengisi jenis ini.
- Nama wajib hanya di formulir, tidak di server, supaya data lama tetap terbaca. Level teks bebas, maksimal 20 karakter.
- Uji: tes Python 228 lulus, 11 dilewati; `tsc` dan `oxlint` bersih. Uji Gemini asli dengan 5 CV sintetis (JLPT, HSK, DELF, Cambridge, Goethe, TOPIK, Duolingo): sertifikat non-bahasa dan kursus tanpa hasil tes tidak ikut terambil. Belum diuji ke 19 CV nyata (butuh persetujuan pemilik).
- Catatan kecil: tingkat kadang ikut di nama ("HSK 4", "Cambridge English B2 First"), kolom level kosong. Hasilnya benar, hanya kurang rapi.
- Belum dicek: tampilan kolom baru di browser production.
- Dokumen logika sistem ada di `docs/ARSITEKTUR.md`.
- Deploy ini (build frontend + restart layanan) juga membawa perubahan lokal sebelumnya yang di bagian "Lanjutan Codex" tercatat belum deploy: rubrik rule-v8 dan ekstraksi v3. Sejak restart ini production memakainya; penilaian lama tidak ditimpa, hanya lamaran baru atau penilaian ulang yang memakai rule-v8.


## Domisili dan keahlian dari CV, 19 November 2026 (sudah deploy)

- Domisili: kota dibaca dari baris kontak, baris alamat, dan baris lokasi di bawah judul CONTACT (`_header_city` di `src/ingestion/extractor.py`, daftar kota di `cv_parser.CITY_NAMES`). Lokasi kantor, tempat lahir, dan kampus tidak dibaca; lebih dari satu kota berarti kosong. Uji lokal 19 CV: 13 terbaca (sebelumnya 2). Breakdown 1.2d.
- Keahlian: username akun media sosial, nama kota, dan kata sisa tidak lagi lolos (`social_handles`, `is_skill_item`), di jalur Gemini dan pembaca cadangan. Sebelumnya username telanjang seperti pada CV 3605 bisa terkirim ke Jev lewat keahlian.
- Tes Python 234 lulus, 11 dilewati. Verifikasi memakai teks CV tersimpan di `cv_uji/.teks` secara lokal; tidak ada CV nyata yang dikirim ke layanan luar. Efek di production baru terlihat pada CV yang diunggah setelah deploy.
- Penyebutan di dokumen memakai "rule" tanpa nomor versi; pengenal `rule-v8` di kode dan database tidak diubah karena dipakai membedakan catatan penilaian lama.


## Simpan CV, 20 November 2026 (sudah deploy)

- Berkas CV pelamar disimpan permanen di tabel `cv_files` (migrasi 9, terenkripsi). Breakdown 1.3d dan 1.3e; PRD bagian 2.
- Alur: `/extract-draft` menyimpan berkas dan memberi `cv_token`; token ikut formulir dan ditautkan saat kirim. Berkas tak terkirim dibuang setelah 24 jam. Batas 10 MB.
- Recruiter: Buka formulir, lalu Unduh CV. Pelamar: Lamaran Saya, Lihat formulir (hanya baca, tanpa skor), lalu Unduh CV. Unduhan tidak dicatat (keputusan pemilik).
- Teks persetujuan pelamar bertambah satu kalimat dan versinya naik ke 2026-11-20.1. Akun pelamar lama menyetujui versi sebelumnya; belum ada alur persetujuan ulang. Teks ini masih draf yang belum diperiksa tim hukum.
- Lamaran yang sudah ada tidak punya CV tersimpan.
- Tes: Python 241 lulus; tes PostgreSQL 11 lulus; `tsc` dan `oxlint` bersih. Sudah di-build dan di-restart; migrasi 9 berjalan di production pada 20 November 2026. Tampilan tombol baru di browser belum dilihat.


## Uji di production, 19 sampai 20 November 2026

Tiga lowongan uji sempat ada di production. **Per 20 November 2026 lowongan "Uji Coba" (`VAC-176ECA`) dan "Uji Coba (OLD)" (`VAC-FF6802`) beserta 38 kandidatnya sudah dihapus atas keputusan pemilik** (backup: `cv_uji/backup_produksi_*_sebelum_hapus_uji_coba_dan_old.dump`; 9 catatan akses kontak dan 60 catatan penilaian milik kandidat itu ikut terhapus). Lowongan "Uji Coba 2" (`VAC-153774`) sempat terhapus karena salah paham, lalu **dipulihkan penuh dari backup** (19 lamaran, 19 CV tersimpan, 20 catatan penilaian). Lowongan itu masih terbuka dan terlihat di portal pelamar publik. Tabel di bawah adalah keadaan sebelum penghapusan:

| Lowongan | ID | Isi |
| :--- | :--- | :--- |
| Backend Engineer (Associate) - Uji Coba (OLD) | `VAC-FF6802` | 19 kandidat dari sistem lama |
| Backend Engineer (Associate) - Uji Coba | `VAC-176ECA` | 19 kandidat, auto-fill dibiarkan utuh, kolom kosong diisi dummy |
| Backend Engineer (Associate) - Uji Coba 2 | `VAC-153774` | 19 kandidat, kolom yang salah dikoreksi manual dari CV; CV tersimpan |

- Skor rata-rata: Uji Coba 57,1; Uji Coba 2 52,4 (turun karena pendidikan dummy D4/S1 pada uji pertama diganti sesuai CV). Jev stabil, selisih rata-rata antar-uji 1,4 poin.
- Perbaikan yang ditemukan lewat uji ini: TOEFL/IELTS/TOEIC yang dipilih model sebagai "Lainnya" diarahkan ke jenis baku; rentang tahun pekerjaan tidak dianggap telepon saat membaca domisili.
- Masih terbuka: baris kontak yang terlalu panjang (>160 karakter) membuat domisili tidak terbaca (CV 3716, "Address: Cilacap"). Pasangan tanggal dan perusahaan di sebagian CV masih salah dibaca.
- Laporan (lokal, tidak di-commit): `data/Laporan_TIG_Sistem_Terbaru.pdf`, `data/Laporan_Uji_Coba_2.pdf`, `data/Laporan_Verifikasi_Ekstraksi_Terbaru.pdf`. Backup database sebelum uji: `cv_uji/backup_produksi_*.dump`.
- Ide yang belum dikerjakan: membandingkan ekstraksi memakai `ag/gemini-3.8-flash` (sekarang `-low`) dan ringkasan memakai `-low`. Ekstraksi memakai Low karena pelamar menunggu dan batas waktunya 30 detik; belum diuji apakah model biasa lebih akurat dan masih muat di batas waktu.
- Kandidat uji berisi nama dan kontak asli dari CV (terenkripsi). Dibiarkan atas keputusan pemilik.


## Arsip dan hapus lowongan, 20 November 2026

- Kelola Lowongan: tombol **Arsipkan** dan **Hapus** per lowongan, masing-masing dengan pop up konfirmasi. Bagian "Arsip" menampilkan lowongan terarsip dengan tombol Pulihkan dan Hapus. Breakdown 3.2e; PRD bagian 2.
- Hapus permanen: wajib mengetik nama lowongan; semua lamaran ikut terhapus (formulir, data pribadi, CV, penilaian). Lowongan program yang sudah punya lamaran hanya bisa diarsipkan. Tidak ada tong sampah; backup `pg_dump` dulu bila ragu.
- Tes Python 245 lulus; tes PostgreSQL 12 lulus; `tsc` dan `oxlint` bersih. Tampilan pop up di browser belum dilihat langsung.


## Umpan balik TIG, 7 Desember 2026 (sudah deploy)

TIG memilih sistem ini (LLM + Jev) dan minta perbaikan. Dikerjakan di worktree `.claude/worktrees/revisi-tig` (branch `revisi-tig` dari `redesign-ui`), jadi production tidak tersentuh.

| Umpan balik | Status |
| :--- | :--- |
| Tombol Lihat/Unduh CV langsung di Detail Kandidat | Selesai, breakdown 1.3g. Kartu "Berkas CV"; PDF dibuka di tab baru (`?inline=true`, CSP sandbox), DOCX diunduh |
| Kolom Link/Portofolio (GitHub/LinkedIn) | Selesai, breakdown 1.3f. Isian "Tautan Profil & Portofolio" (maks. 5), terisi otomatis dari CV (`src/ingestion/profile_links.py`). Data pribadi: terenkripsi, tidak ke Jev/Gemini, tidak memengaruhi skor. Uji lokal: 16 dari 19 CV terbaca |
| Ekstraksi pengalaman dan keahlian | **Selesai 10 Desember 2026** (`ekstraksi-cv-v5`, commit `202932f`). Lihat bagian "Ekstraksi v5" di bawah. Uji 19 CV: jabatan berisi perusahaan 0, keahlian berupa kalimat 12 → 0, daftar dalam kurung tidak dipecah ±7 → 0, Peta Bakat sebagai keahlian 8 → 0 |
| Kalibrasi rentang skor (0 dari 19 kandidat ≥ 80) | Belum. Batas Tinggi ≥ 80 tertulis di Rule 6.1. Butuh penilaian manual HR TIG untuk 19 CV sebagai acuan sebelum rubrik diubah. Templat penilaian HR dan `scripts/calibrate_scores.py` disiapkan 10 Desember 2026; halaman Penilaian HR di aplikasi ditambahkan 14 Desember 2026 (lihat bagian "Kalibrasi skor") |
| Pindah ke API resmi | Belum, ditunda pemilik. Tidak perlu ubah kode: ganti empat nilai `.env` (`LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL`, `CV_EXTRACTOR_MODEL`; awalan `cx/` atau `ag/` hanya untuk 9router), uji `scripts/cv_eval_ai.py` ke 19 CV, lalu restart. Butuh API key, persetujuan ubah `.env` production, dan keputusan K-10 |

Tambahan: keterangan "Bobot Dimensi: 35%" di formulir pelamar dihapus (breakdown 1.7); kota yang menempel di depan jabatan ("PT X | Bandung Software Engineer") dibuang.

Tes: Python 269 lulus, 13 dilewati, 1 gagal yang sudah ada sebelumnya (`test_wrapped_layout_cv_is_read_completely`: durasi "Present" bergantung tanggal hari ini, 30 vs 29). PostgreSQL 12 lulus. `tsc` dan `oxlint` bersih.

Preview: server uji di worktree, `127.0.0.1:8020` (`tests.e2e_app`, Jev tiruan, database `candidate_screening_test`, tanpa Gemini), dibuka lewat `ssh -N -L 8020:127.0.0.1:8020 alifihsan@100.70.192.27`. Akun Recruiter `hr.e2e@contoh.test`, pelamar `pelamar.preview0@contoh.test`; data sintetis. Sudah dicek dengan screenshot: kartu Berkas CV, tautan di formulir Recruiter dan pelamar, pengalaman terbaca. Di preview, jenjang pendidikan bisa salah karena Jev tiruan ikut memeriksa jenjang; bukan bug production.

Sudah digabung ke `redesign-ui` (fast-forward), di-build, dan layanan di-restart pada 7 Desember 2026; tidak ada migrasi database. Belum di-push. Efek ekstraksi hanya terlihat pada CV yang diunggah setelah deploy; lamaran lama tidak berubah.


## Server kedua dan ekstraksi v5, 9 sampai 10 Desember 2026

### Server kedua (milik Rifqi)

Production kedua, terpisah dari server di bagian atas dokumen ini; database dan akunnya tidak berbagi.

| Bagian | Keterangan |
| :--- | :--- |
| Alamat | https://rekrutmen-tig.rifqisetiawan.my.id (Caddy di container `gateway-caddy`, config `/srv/gateway/caddy/conf.d/rekrutmen-tig.caddy`) |
| Kode | `/srv/projects/ai-candidate-screening-ranking`, branch `main`. Layanan systemd `candidate-screening` (user `candidate`, `127.0.0.1:8000`) |
| Database | PostgreSQL 16 sistem di port **5433** (`PGPORT=5433` di `.env`); port 5432 dipakai aplikasi lain |
| Frontend | Di-build dengan Node 22 di `/opt/node22`; Node sistem (18) tidak diubah |
| AI generatif | 9router lokal, **Codex `cx/gpt-6.1-sol`** untuk ringkasan dan ekstraksi. Akun Antigravity (`ag/*`) di 9router mengembalikan 404 untuk semua model, jadi tidak dipakai. Masih bukan API resmi (K-10) |
| Lowongan | `VAC-BE-01` Backend Developer (dirapikan 9 Desember 2026) beserta empat lowongan lain |
| Rollback | Tag `sebelum-ekstraksi-v5` menunjuk versi sebelum v5 |

### Ekstraksi v5 (commit `202932f`, sudah deploy dan push)

- Prompt `ekstraksi-cv-v5`: perusahaan dan jabatan dipisah; keahlian berupa nama singkat (paling banyak 4 kata), bukan kalimat tugas; daftar dalam kurung dipecah; notasi outsourcing "PT A (OS PT B)" disalin utuh; hasil tes bakat (Peta Bakat, DISC, MBTI) bukan keahlian.
- Pengaman setelah jawaban model: `fix_company_title` memisahkan perusahaan dan jabatan yang tergabung atau tertukar; keahlian dipecah ulang di kurung; kalimat tugas dan salinan uraian kerja dibuang (`is_skill_phrase`).
- Pembaca kode: "PT X - Bandung | Jabatan" tidak lagi menyisakan "|" di jabatan.
- **Bug privasi diperbaiki:** nomor `+(62) 8xx…`, `(62) 8xx…`, `0853.xxxx.xxxx`, telepon rumah `(021) …`/`022-…`, dan `+(65) …` sebelumnya lolos penyaring dan ikut terkirim ke AI (dan berpotensi ke Jev). Pemindaian teks 19 CV setelah perbaikan: tidak ada kontak, tautan pribadi, atau nama pelamar yang tersisa.
- **Batas waktu ekstraksi 100 detik** (`CV_EXTRACTOR_TIMEOUT`, bawaan 100), tidak lagi dibatasi `LLM_TIMEOUT`. Sebelumnya efektif 30 detik: dengan Sol, 5–6 dari 19 CV melewatinya dan jatuh ke pembaca kode. Itu penyebab utama "perusahaan masuk jabatan" di production, karena saat AI benar-benar membaca CV tidak ada kasus seperti itu.
- Tes: Python 305 lulus, 13 dilewati, 1 gagal yang sudah ada sebelumnya (`test_wrapped_layout_cv_is_read_completely`, bergantung tanggal hari ini).

### Uji 19 CV (tanpa Jev)

Atas keputusan pemilik, teks tersaring 19 CV yang sama dikirim ke Codex lewat 9router. Batas waktu uji 180 detik supaya setiap CV dibaca AI.

| Ukuran | v4 + Sol | v5 + Sol | v5 + Terra | v5 + Luna |
| :--- | ---: | ---: | ---: | ---: |
| Median / terlama (dtk) | 21 / 80 | 23 / 78 | 17 / 60 | 19,5 / 37 |
| Keahlian berupa kalimat | 12 | 0 | 1 | 0 |
| Durasi kosong / salah | 22 / 0 | 25 / 0 | 23 / 0 | 6 / 3 |
| CV dengan tautan terbaca | 16 | 16 | 16 | 16 |

- **Dipilih Sol.** Terra lebih cepat tetapi membuang lebih banyak keahlian sah (Firebase, SCSS, Vuex, Chart.js, Spatie, Queues). Luna memasangkan tanggal ke pekerjaan yang salah di CV dua kolom (3 dari 15 durasi yang dicek), yang lebih berbahaya daripada durasi kosong (G-02).
- Konsistensi Sol (3 run): pengalaman identik di 16 dari 19 CV, kemiripan keahlian rata-rata 91%. Yang berubah-ubah hanya keahlian pinggiran ("MVC", "OOP", "Time Management").
- Dengan pengaturan bawaan baru (100 detik): 19 dari 19 CV dibaca AI.
- Laporan lengkap dan hasil mentah ada di laptop pemilik (tidak di-commit, berisi data pelamar).

### Masih terbuka

- Kalibrasi skor (bagian berikut) dan uji akhir 19 CV lewat Jev (berbayar, sekali, setelah kalibrasi).
- 25 dari 100 pengalaman tanpa durasi di CV dua kolom: model sengaja tidak menebak. Pelamar perlu diingatkan mengisinya.
- Breaker ekstraksi: satu CV yang timeout membuat semua ekstraksi AI dilewati selama 2 menit. Pertimbangkan hanya memicunya untuk error koneksi atau 5xx.
- Batas 30 keahlian memotong daftar panjang (CV 3542).


## Kalibrasi skor, 10 Desember 2026 (persiapan)

Kenapa tidak ada kandidat yang mencapai Tinggi (≥ 80): Jev memilih satu dari 5 level per pertanyaan (0, 25, 50, 75, 100). Kandidat yang di semua dimensi "sebagian besar sesuai" mendapat 75; untuk ≥ 80 sebagian dimensi harus "sesuai penuh". Batas 80 tidak cocok dengan skala itu, tetapi keputusan mengubah batas, skala, atau rubrik harus berdasarkan penilaian HR.

Langkah:

1. HR TIG menilai 19 CV terhadap lowongan `VAC-BE-01`, di aplikasi (menu Recruiter "Penilaian HR", lihat di bawah) atau lewat templat Excel (tidak di-commit karena berisi nama pelamar). Lowongannya harus sama dengan yang dipakai saat sistem menilai: uji TIG November memakai lowongan lain (`VAC-153774`, syarat berbeda).
2. 19 CV dinilai sistem lewat Jev (uji akhir berbayar), lalu skor diekspor ke CSV `no_cv,skor,kategori` (rincian dimensi boleh ditambahkan).
3. `python scripts/calibrate_scores.py penilaian_hr.xlsx skor_sistem.csv` menampilkan selisih skor, kecocokan kategori, korelasi urutan, dan batas Tinggi yang paling cocok dengan penilaian HR.
4. Pemilik memutuskan perubahannya; skor lama tidak ditimpa.

### Penilaian HR di aplikasi, 14 Desember 2026

Menu Recruiter "Penilaian HR" (`/recruiter/penilaian`) punya dua tab:

- **Nilai Kandidat**: daftar lamaran per lowongan, diurutkan menurut ID lamaran dan tanpa skor sistem, supaya HR menilai tanpa terpengaruh AI. Untuk tiap lamaran HR bisa membuka CV dan formulir, lalu mengisi level per dimensi (opsional, skala 0/25/50/75/100 seperti rubrik Jev), skor akhir 0–100, kategori, keputusan wawancara, dan catatan. Setiap akun Recruiter menyimpan satu penilaian per lamaran; menyimpan lagi menimpa penilaiannya sendiri.
- **Perbandingan Skor** (`/recruiter/penilaian/perbandingan`): skor sistem berdampingan dengan penilaian HR, ditambah korelasi urutan, kecocokan kategori, batas Tinggi/Sedang yang paling cocok dengan HR, pemetaan linear, dan peluang urutan kandidat wawancara. Beberapa penilai dirata-rata (kategori dan wawancara memakai suara terbanyak).

Halaman ini hanya menghitung: batas kategori, rubrik, dan skor yang tersimpan tidak berubah. Data di tabel `hr_reviews` (migrasi 10), ikut terhapus bila lowongannya dihapus. Perhitungannya di `src/screening/calibration.py`, dipakai juga oleh `scripts/calibrate_scores.py`.

Perubahan lain di rilis yang sama:

- Ekstraksi CV: satu CV yang lewat batas waktu tidak lagi menonaktifkan AI untuk pelamar lain. Jeda 2 menit hanya dipicu gagal koneksi, galat 5xx, atau dua batas waktu berturut-turut.
- Batas jumlah keahlian dari CV naik dari 30 ke 50 (`MAX_SKILLS` di `src/ingestion/cv_parser.py`).
- Formulir pelamar: pengalaman tanpa durasi diberi contoh cara mengisi, dan setelah CV dibaca muncul pengingat jumlah pengalaman yang durasinya masih kosong.
- Tes `test_wrapped_layout_cv_is_read_completely` tidak lagi bergantung tanggal hari ini.
