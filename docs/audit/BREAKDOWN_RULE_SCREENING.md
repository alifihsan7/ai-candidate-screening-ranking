# Breakdown Rule Screening CV - TIG terhadap sistem

Acuan production dan perubahan lokal. Perubahan 19 November 2026 pada rubrik rule-v8 dan ekstraksi v3 sudah disiapkan di kode; belum di-deploy.

Status:
- ✅ sesuai aturan
- 🔷 beda dari aturan atas keputusan pemilik produk; alasannya di baris itu dan di PRD bagian 2
- ⚠️ beda dari aturan dan belum diputuskan; perlu diperbaiki atau diputuskan
- ➕ hal yang tidak diatur aturan; sistem mengambil keputusan sendiri

Istilah: "HR" di Rule tampil sebagai "Recruiter" di aplikasi (keputusan pemilik produk, 18 November 2026). Di kode dan database perannya tetap `hr`.

Penjelasan teknis ada di [PRD_SCREENING_JEV.md](../prd/PRD_SCREENING_JEV.md). Temuan audit awal ada di [AUDIT_RULE_SCREENING_CV_TIG.md](AUDIT_RULE_SCREENING_CV_TIG.md).

## Bagian 1. Alur singkat

| No | Aturan | Sistem sekarang | Status |
| :-- | :--- | :--- | :--: |
| 1.1 | Unggah CV opsional, format PDF atau Word | Lamaran bisa dikirim tanpa CV. PDF dan .docx diterima; pemilih file hanya menawarkan keduanya. Berkas .doc lama ditolak server dengan pesan untuk menyimpan ulang sebagai .docx atau PDF | ✅ |
| 1.2a | CV dibaca dan formulir terisi otomatis: data diri, pendidikan, pengalaman, keahlian, bahasa | Docling membaca berkas dan memecah bagian. Data diri diambil kode di server. Pendidikan, pengalaman, proyek, keahlian, dan bahasa disusun Gemini dari teks CV tanpa nama, kontak, alamat, usia, dan baris data terlarang (bagian yang dikenali berlabel, sisanya sebagai teks lainnya; bagian kontak tidak dikirim); setiap nilai wajib ada di teks CV. Bila Gemini gagal, dipakai pembaca kode. Bagian yang dijawab Gemini dipakai apa adanya, tidak dicampur dengan hasil pembaca kode (keputusan pemilik produk, 19 November 2026). Jev memeriksa apakah tiap entri pengalaman benar pekerjaan. Isian yang tidak terbaca dibiarkan kosong, tidak dikarang. Pembaca kode kini menangani CV dua kolom yang terpecah antar baris: nama dua baris, judul pekerjaan yang membungkus, salah ketik nama bulan, "0S" hasil OCR, alamat yang tercampur di keahlian, dan domisili yang membungkus. Diuji lokal dengan 19 CV nyata (`scripts/cv_eval.py`; folder `cv_uji/` tidak di-commit; tanpa Gemini, 19 November 2026): nama terbaca benar 18 dari 18 CV yang memuat nama (sebelumnya 14), nama tidak lagi bocor ke teks yang dikirim ke Gemini (sebelumnya 3 CV), tautan Markdown dari PDF hasil pindai dibuang, judul bagian seperti "Education Level", "Framework Knowledge", "Informasi Tambahan", dan salah ketik "Orgnaisasi" dikenali, baris gelar di atas nama kampus ikut entrinya, dan pola pengalaman (jabatan dan perusahaan dua baris, tanggal "April, 2023", tanggal di baris jabatan, "Jabatan PT Nama") terbaca | ✅ |
| 1.2c | — | Perubahan lokal 19 November 2026, ekstraksi v3: model mengutamakan pasangan bulan/tahun pada detail pekerjaan yang sama. Rentang tahun saja dibiarkan tanpa durasi, tidak diasumsikan Januari–Desember; kandidat melengkapinya sebelum mengirim. Tanggal model harus cocok dengan rentang tanggal yang tertulis, bukan hanya tahunnya. Label peran Lecturer/Developer/Researcher/Quality Engineer dibuang dari keahlian, kemampuan teknis dan nonteknis tetap boleh. Tidak mencampur hasil model dengan pembaca kode. Sesuai instruksi pemilik untuk melanjutkan perbaikan otomatis | ➕ |
| 1.2b | CV scan atau gambar tidak dapat dibaca; kandidat mengisi manual | CV gambar tetap dibaca dengan OCR (Docling + Tesseract). Ini keputusan pemilik produk, 15 November 2026. Kandidat diberi catatan untuk memeriksa ejaan dan angka | 🔷 |
| 1.3 | Kandidat meninjau dan mengubah isian sebelum mengirim | Ada | ✅ |
| 1.3a | — | Peran dan hasil proyek opsional (boleh kosong), karena CV sering hanya menyebut nama proyek dan kolom yang tidak ditemukan dibiarkan kosong (G-02). Bila server menolak lamaran (422), pesan error menyebut bagian formulir dan isiannya, bukan hanya kode HTTP. Permintaan pemilik produk lewat laporan gagal kirim, 19 November 2026 | ➕ |
| 1.3b | — | Perubahan lokal 19 November 2026 (belum deploy): pada Sertifikat Bahasa, pilihan "Sertifikasi Bahasa Lainnya" kini punya kolom **Nama Sertifikasi** (wajib, maksimal 60 karakter, misalnya JLPT atau HSK), **Skor** (angka, kalau ada), dan **Level** (teks, kalau ada, misalnya N2 atau B2). Wajib mengisi skor atau level. Nama dan hasilnya ikut terkirim ke Jev (`nama_tes`, `skor`, `level_tes`) setelah disaring kontaknya, dan tampil di Detail Kandidat. TOEFL, IELTS, dan TOEIC tidak berubah (skor wajib) | ➕ |
| 1.3c | — | Perubahan lokal 19 November 2026 (belum deploy), ekstraksi `ekstraksi-cv-v4`: Gemini boleh mengisi sertifikasi bahasa lainnya (JLPT, HSK, DELF, dan sejenisnya) dari CV. Nama dan skor atau levelnya wajib tertulis di teks CV, bila tidak dibuang (G-02). Sertifikat non-bahasa, kursus tanpa hasil tes, dan bahasa yang hanya disebut tanpa hasil tes tidak diambil. Pembaca cadangan tanpa AI belum mengisi jenis ini. Kandidat tetap meninjau sebelum mengirim | ➕ |
| 1.3d | — | Perubahan lokal 20 November 2026 (permintaan pemilik produk): **berkas CV yang diunggah pelamar disimpan permanen** di database, terenkripsi dengan `PII_ENCRYPTION_KEY`. Berkas tertaut ke lamaran saat formulir dikirim lewat kode `cv_token`; berkas yang tidak pernah dikirim bersama lamaran dibuang setelah 24 jam. Maksimal 10 MB. Recruiter mengunduh dari "Buka formulir" di Detail Kandidat (`GET /dossiers/{id}/cv`). Unduhan CV **tidak dicatat** di log akses (keputusan pemilik produk). Jev dan Gemini tetap tidak pernah menerima berkas aslinya. Teks persetujuan pelamar ditambah kalimat tentang penyimpanan CV (versi 2026-11-20.1) | ➕ |
| 1.3e | — | Perubahan lokal 20 November 2026: di "Lamaran Saya", pelamar membuka formulir lamarannya sendiri dalam pop up **hanya baca**, lengkap dengan tombol Unduh CV (`GET /applicant/applications/{id}/form` dan `/cv`). Hanya lamaran milik akun itu; tanpa skor, penilaian, atau ringkasan, sejalan dengan 1.7 | ➕ |
| 1.3f | — | Perubahan lokal 7 Desember 2026, dari umpan balik TIG (11 dari 19 CV mencantumkan GitHub/LinkedIn): formulir pelamar punya isian **Tautan Profil & Portofolio** (tidak wajib, paling banyak 5). Diisi otomatis dari CV: alamat profil LinkedIn (`/in/`), GitHub, GitLab, Behance, Dribbble, Medium, situs di github.io/netlify/vercel/pages.dev, dan tautan berlabel Portfolio atau Website, termasuk alamat di balik teks tautan PDF dan alamat yang terpotong ganti baris. Hanya tautan yang tertulis sebagai alamat; nama pengguna saja ("Github: budi") tidak diubah menjadi tautan (G-02). Halaman perusahaan di LinkedIn, Facebook, X, Instagram, YouTube, dan tautan proyek klien tidak diambil. Uji lokal 19 CV: 16 CV punya tautan terbaca. Tautan termasuk data pribadi Rule Bagian 5: disimpan terenkripsi bersama kontak, tampil di formulir lamaran untuk Recruiter dan di formulir milik pelamar, tidak dikirim ke Jev maupun Gemini, dan tidak memengaruhi skor. Server menolak tautan yang bukan http(s) | ➕ |
| 1.3g | — | Perubahan lokal 7 Desember 2026, dari umpan balik TIG: Detail Kandidat punya kartu **Berkas CV** dengan tombol **Lihat CV** (PDF dibuka di tab baru) dan **Unduh CV**, tanpa harus membuka formulir dulu. Pop up formulir juga mendapat tombol Lihat. Berkas DOCX hanya bisa diunduh. Seperti unduhan, melihat CV tidak dicatat (keputusan pemilik produk 20 November 2026) | ➕ |
| 1.2d | — | Perubahan lokal 19 November 2026: (1) Domisili terisi dari baris kontak, baris alamat (Jl., RT/RW, kode pos), atau baris lokasi di bawah judul CONTACT, memakai daftar kota besar. Lokasi kantor, tempat lahir, dan kampus tidak dibaca; bila baris-baris itu menyebut lebih dari satu kota, domisili dibiarkan kosong (G-02). Kandidat tetap meninjau. Pada uji lokal 19 CV (tanpa layanan luar), domisili terbaca di 13 CV; sebelumnya hanya 2 menurut laporan uji. Enam sisanya dibiarkan kosong: satu menyebut tiga kota sekaligus, dua hanya menyebut tempat lahir atau lokasi kantor, dan tiga tidak menyebut kota. (2) Username akun media sosial yang tertulis di CV, nama kota, dan kata sisa ("in", "di") tidak lagi masuk Keahlian, di jalur Gemini maupun pembaca cadangan | ➕ |
| 1.2e | — | Perubahan lokal 7 Desember 2026, dari umpan balik TIG (pengalaman: nama perusahaan masuk jabatan; keahlian terpecah tanda kurung, uraian kerja masuk keahlian). Pada uji 20 November, CV yang paling salah ternyata diisi pembaca cadangan tanpa AI karena Gemini (9router) timeout. Pembaca cadangan kini mengenali: jabatan dan perusahaan di satu baris tanpa pemisah ("Full Stack Developer Nama Perusahaan"); perusahaan di atas jabatan; baris tanggal berawalan "-"; titik singkatan "PT." bukan akhir kalimat; perusahaan dan kota sebelum tanggal lalu jabatan di bawahnya; pasangan jabatan lalu perusahaan bila tanggal ada di kolom lain (durasi hanya diisi bila blok entri memuat tepat satu rentang tanggal, selain itu kosong, G-02); pekerjaan yang terbaca di bawah judul Keahlian dipindah ke Pengalaman bila ada jabatan di dekat tanggalnya (pelatihan bertanggal tidak ikut). Keahlian dipecah dengan memperhatikan kurung ("PHP (Laravel, Yii)" menjadi PHP, Laravel, Yii), singkatan bergaris miring (CI/CD, UI/UX) tetap satu, tingkat kemahiran dan keterangan dalam kurung dibuang, dan nama perusahaan, tahun, negara, atau username akun tidak masuk keahlian. Lokasi yang menempel di nama perusahaan ("\| Bandung", "- Singapore", ", Jakarta") dibuang di kedua jalur, Gemini dan pembaca cadangan; nama yang hanya lokasi ("Remote") dikosongkan. Uji lokal 19 CV (teks tersimpan, tanpa layanan luar, pembaca cadangan): jabatan yang tampak benar bertambah di 8 CV (total 50 menjadi 72), entri dengan nama perusahaan bertambah di 8 CV; di 3 CV isian perusahaan yang sebenarnya lokasi ("Remote", "Bandung, West Java, Indonesia") kini kosong. Pada draf Gemini uji 20 November, pembuangan lokasi membetulkan 17 nama perusahaan di 3 CV. Masih tersisa: jabatan yang diawali nama perusahaan ("Rensa Wallpaper Full Stack Web Developer", "Folkatech \| Full Stack Developer") dan CV yang tidak punya pola di atas | ➕ |
| 1.4a | AI menilai dari data formulir, bukan file CV | Jev hanya menerima data formulir yang sudah melewati daftar izin data pribadi | ✅ |
| 1.4b | Hasil: skor 0–100 dan 4 subskor | Ada. Untuk lowongan program, 4 subskor adalah rincian opsi utama (lihat 7.6) | ✅ |
| 1.4c | Ringkasan, kelebihan, dan kekurangan dari model AI | Hybrid. Jev memberi semua angka, lalu Gemini 3.8 Flash menulis teksnya dari temuan Jev. Tulisan diperiksa sebelum dipakai. Bila gagal atau tidak lolos, dipakai kalimat susunan kode | ✅ |
| 1.5a | HR melihat skor dan penjelasan, serta bisa mengurutkan dan memfilter berdasarkan skor | Ada | ✅ |
| 1.5b | HR dapat meminta penilaian ulang | Ada. Jev dipanggil lagi, bukan mengambil hasil lama | ✅ |
| 1.5c | Status kandidat diubah manual oleh HR | Ada, dengan catatan dan riwayat siapa yang mengubah | ✅ |
| 1.5d | — | Jejak penilaian AI: di Detail Kandidat, Recruiter bisa membuka jawaban Jev per pertanyaan (nilai tiap kriteria, tier kampus, kompetensi dan kualifikasi terpenuhi atau tidak) beserta keyakinan dan sebaran peluangnya. Jev tidak menulis alasan, jadi yang tampil hanya jawabannya. Hanya untuk Recruiter, tidak tampil ke pelamar. Permintaan pemilik produk, 19 November 2026 | ➕ |
| 1.7 | — | Yang tidak boleh dilihat pelamar: hasil penilaian AI (skor, skor per kriteria, kategori, ringkasan, kelebihan, kekurangan, jejak jawaban Jev), bobot kriteria dan daftar kampus tier 1 sampai 3, data pelamar lain, catatan dan alasan di riwayat tahap, status dan pesan galat penilaian, serta lowongan yang ditutup. Pelamar hanya melihat isi lowongan yang dibuka ("Lihat detail" membuka halaman sendiri di `/lamar/lowongan/<id>`, bukan kartu yang melebar) dan posisi serta tahap lamarannya sendiri. Endpoint lowongan publik tidak lagi mengirim bobot dan tier kampus (sebelumnya terkirim ke siapa saja). Dijaga uji `tests/test_applicant_visibility.py`. Perubahan lokal 7 Desember 2026: keterangan "Bobot Dimensi: 35%" di bagian Pengalaman formulir pelamar dihapus (angka bawaan yang tertulis mati di tampilan, bukan dari lowongan) dan diganti petunjuk pengisian. Rentang gaji lowongan tetap tampil. Keputusan pemilik produk, 19 November 2026 | ➕ |
| 1.5e | — | Formulir lamaran: di Detail Kandidat, Recruiter menekan "Buka formulir" dan isian lengkap tampil di pop up seperti yang dikirim pelamar (Data Diri & Kontak dengan label dan urutan sama seperti formulir pelamar: nama lengkap, email, nomor WhatsApp/HP, kota/domisili; lalu pendidikan, pengalaman, proyek, keahlian, bahasa, preferensi). Formulir pelamar tidak punya isian tanggal lahir, jenis kelamin, agama, atau media sosial umum, jadi tampilan Recruiter tidak memuatnya; tautan profil dan portofolio tampil sejak 1.3f. Setiap pembukaan formulir dicatat (siapa, kandidat mana, kapan). Kunci kontak yang lama diganti tombol formulir ini. Rule Bagian 5 hanya melarang data itu dipakai menilai, jadi tampilan ini tidak melanggarnya. Keputusan pemilik produk, 19 November 2026 | ➕ |
| 1.6 | — | Portal pelamar (`/lamar`) dan portal Recruiter (`/recruiter`) terpisah; hanya halaman depan (`/`) yang menautkan keduanya. Pelamar wajib masuk akun sebelum membaca CV dan mengirim lamaran; daftar lowongan tetap terbuka. Saat mendaftar, pelamar wajib mencentang persetujuan pemrosesan data (termasuk penilaian dengan bantuan AI); versi teks dan waktunya disimpan. Teks persetujuan masih draf, belum diperiksa tim hukum. Di "Lamaran Saya" pelamar hanya melihat posisi dan tahap, tanpa skor. Keputusan pemilik produk, 18 November 2026 | ➕ |
| 1.6a | — | Refresh tetap di halaman yang sama: "Lamaran Saya" (`/lamar/lamaran-saya`) dan tab Daftar Kampus (`/recruiter/lowongan/kampus`) punya alamat sendiri. Formulir lamaran yang belum terkirim dipulihkan setelah refresh dari draf di penyimpanan sesi browser (hanya untuk pelamar yang sama; dihapus saat keluar, lamaran terkirim, atau tab ditutup). Berkas CV tidak disimpan. Permintaan pemilik produk, 19 November 2026 | ➕ |

## Bagian 2. Kriteria dan bobot

| No | Aturan | Sistem sekarang | Status |
| :-- | :--- | :--- | :--: |
| 2.1 | Bobot default: Keahlian 40%, Pengalaman 35%, Pendidikan 15%, Preferensi 10% | Sama | ✅ |
| 2.2 | Isi yang dinilai pada tiap kriteria | Pertanyaan ke Jev mengikuti teks aturan | ✅ |
| 2.3 | Fresh graduate pada posisi junior dinilai dari potensi dan proyek yang relevan | Centang "fresh graduate" di formulir dikirim ke Jev sebagai `lulusan_baru` | ✅ |
| 2.4 | Bobot diatur admin per posisi, total wajib 100% | Ada. Ditolak bila total bukan 100%. Peran admin digabung ke HR: hanya ada satu peran, HR, yang mengatur bobot, lowongan, dan daftar kampus. Keputusan pemilik produk, 18 November 2026 | 🔷 |
| 2.5 | Skor akhir ditentukan AI, bukan rumus; bisa sedikit berbeda bila dinilai ulang | Skor akhir selalu jawaban Jev untuk pertanyaan `skor_akhir`; mesin rumus lama sudah dihapus. Bobot disebut sebagai pedoman. Perubahan lokal 19 November 2026: rubrik rule-v8 memakai 5 label yang sama untuk skor akhir, subskor, dan skor opsi program; tetap jawaban AI, bukan rata-rata subskor. Instruksi bonus dan fresh graduate juga disebut di skor akhir | ✅ |

## Bagian 3. Persyaratan per posisi

| No | Aturan | Sistem sekarang | Status |
| :-- | :--- | :--- | :--: |
| 3.1 | Pilihan pendidikan minimum: SMA/SMK, D3, S1, S2, semua jenjang | Ada. S1 ditulis "D4/S1" karena D4 setara S1 (jenjang 6 KKNI) dan lulusan D4 tetap punya pilihan; ada tambahan S3. Keputusan pemilik produk, 18 November 2026 | 🔷 |
| 3.2 | IPK minimum, jurusan, tier kampus, pengalaman, kualifikasi, kompetensi kunci, lokasi, model kerja, rentang gaji, bobot | Semua dapat diatur di menu Kelola Lowongan | ✅ |
| 3.2a | — | Lowongan punya daftar "Pengalaman yang dibutuhkan" (deskripsi), selain angka bulan. Diisi di Kelola Lowongan, tampil di detail lowongan pelamar. Hanya tampilan: tidak dikirim ke Jev dan tidak mengubah skor; ikut dicek peringatan data yang dilarang (Bagian 5). Permintaan pemilik produk, 19 November 2026 | ➕ |
| 3.2b | — | IPK opsional untuk jenjang SMA/SMK, karena SMA tidak punya IPK. Di formulir pelamar kolom IPK diberi tanda "(Opsional)" dan tidak ditagih. Bila kosong, IPK tidak dikirim ke Jev dan instruksi penilaian menyebut bahwa IPK kosong bukan kekurangan. Jenjang lain tetap wajib IPK. Keputusan pemilik produk, 19 November 2026 | ➕ |
| 3.2c | — | Menempel teks beberapa baris ke kolom daftar (kompetensi, kualifikasi, pengalaman, keahlian, dan sejenisnya) memecahnya jadi satu item per baris; tanda butir di awal baris dibuang dan baris kosong diabaikan. Teks satu baris tetap jadi satu item, tidak dipotong. Khusus kolom Kualifikasi, judul bagian pada teks yang ditempel dikenali: "Tanggung jawab" dan "Nilai tambah" menjadi awalan otomatis ("Tanggung jawab: ...", "Nilai tambah: ...") pada baris di bawahnya, "Kualifikasi utama" tanpa awalan, "Ringkasan peran" dilewati, dan judulnya sendiri tidak jadi item. Awalan itu hanya teks biasa; semua item dinilai sama (lihat 3.2d). Permintaan pemilik produk, 19 November 2026 | ➕ |
| 3.2d | — | Kualifikasi di Kelola Lowongan tetap satu kolom. Item berawalan "Nilai tambah:" dinilai sebagai bonus: Jev diberi tahu bahwa terpenuhi boleh menaikkan penilaian dan tidak terpenuhi jangan menurunkannya; di Detail Kandidat yang terpenuhi tampil sebagai kelebihan dan yang tidak terpenuhi tidak pernah jadi kekurangan; hitungan "N dari M kunci terpenuhi" tidak memasukkannya. Item berawalan "Tanggung jawab:" hanya tampilan untuk pelamar: tidak ditanyakan ke Jev dan tidak dinilai. Kualifikasi lain dinilai seperti biasa. Awalan dipasang otomatis dari judul saat teks lowongan ditempel (3.2c), jadi tidak perlu diketik. Rubrik rule-v8 (perubahan lokal): catatan bonus juga ada di skor akhir reguler dan konteks pengalaman. Permintaan pemilik produk, 19 November 2026 | ➕ |
| 3.2e | — | Perubahan 20 November 2026 (permintaan pemilik produk): Recruiter bisa **mengarsipkan** atau **menghapus** lowongan di Kelola Lowongan, masing-masing lewat pop up konfirmasi. Arsip: lowongan ditutup untuk pelamar dan disembunyikan ke bagian "Arsip", data kandidat tetap tersimpan, bisa dipulihkan (tetap tertutup), dan tidak bisa diubah sebelum dipulihkan. Hapus: permanen, menghapus semua lamaran lowongan itu (formulir, data pribadi, CV, penilaian, riwayat tahap, catatan akses), wajib mengetik nama lowongan persis, dan pop up menawarkan "Arsipkan saja". Lowongan program yang sudah punya lamaran hanya bisa diarsipkan | ➕ |
| 3.3 | Semua persyaratan adalah bahan pertimbangan, bukan syarat gugur | Tidak ada penolakan otomatis | ✅ |

## Bagian 4. Nama kampus dan tier kampus

| No | Aturan | Sistem sekarang | Status |
| :-- | :--- | :--- | :--: |
| 4.1 | Nama kampus diambil dari riwayat pendidikan pelamar | Ada | ✅ |
| 4.2 | Kampus dinilai hanya pada lowongan reguler yang daftar Tier 1–3-nya diisi | Sesuai. Di luar itu nama kampus tidak dikirim ke Jev | ✅ |
| 4.3 | **HR** mengisi daftar tier di menu Lowongan > Target Pendidikan | HR membuka menu Kelola Lowongan > Target Pendidikan (satu peran HR, lihat 2.4). Perubahan tier menandai skor kandidat usang, dan HR bisa menilai ulang lowongan itu | ✅ |
| 4.4 | Tier 1 tertinggi, lalu Tier 2, lalu Tier 3; kampus di luar daftar mendapat nilai dasar | Instruksi ke Jev mengikuti teks aturan | ✅ |
| 4.5 | Daftar tier kosong = nama kampus tidak berpengaruh | Sesuai | ✅ |
| 4.6 | Pencocokan nama atau singkatan kampus dilakukan AI, tanpa aturan tetap | Jev yang mencocokkan | ✅ |
| 4.7 | Master daftar kampus beserta singkatan, tanpa tier, hanya untuk saran isian | Ada, 1.157 kampus (208 dengan singkatan atau nama lain), termasuk kampus luar negeri. Sumbernya berkas daftar kampus TIG yang sudah dirapikan, bukan daftar resmi PDDIKTI, jadi kode PT kosong. Label peringkat di berkas itu ("Top 10 PTN", "Top 5 PTS") sengaja tidak diimpor karena daftar ini tidak boleh berisi tier | ✅ |
| 4.8 | Lowongan program tidak memakai tier kampus | Sesuai | ✅ |

## Bagian 5. Data yang tidak digunakan

| No | Aturan | Sistem sekarang | Status |
| :-- | :--- | :--- | :--: |
| 5.1 | Usia/tanggal lahir, jenis kelamin, agama, kontak, dan media sosial tidak dipakai | Tidak dikirim ke Jev maupun Gemini. Penyaring teks CV untuk Gemini juga membuang frasa usia dan baris pendek berisi jenis kelamin, agama, atau status nikah (diuji pada 19 CV nyata secara lokal, 19 November 2026). Uji otomatis gagal bila ada yang terkirim. Tulisan Gemini yang menyinggung hal ini ditolak | ✅ |

## Bagian 6. Kategori skor

| No | Aturan | Sistem sekarang | Status |
| :-- | :--- | :--- | :--: |
| 6.1 | Tinggi ≥ 80, Sedang 50–79, Rendah < 50, Belum dinilai | Sama | ✅ |
| 6.2 | Kategori hanya untuk warna dan filter; tidak ada penolakan otomatis atau nilai lulus | Sesuai | ✅ |
| 6.3 | Tahapan: Seleksi → Asesmen → Interview → SPK, atau Ditolak | Sama | ✅ |

## Bagian 7. Lowongan program / gabungan

| No | Aturan | Sistem sekarang | Status |
| :-- | :--- | :--- | :--: |
| 7.1 | Kandidat dinilai terhadap semua opsi posisi sekaligus | Satu permintaan Jev per opsi, dijalankan paralel | ✅ |
| 7.2 | Kandidat memilih prioritas: skor utama = skor prioritas 1; opsi lain tetap mendapat skor dan alasan singkat | Sesuai | ✅ |
| 7.3 | Kandidat tidak memilih: 2 skor tertinggi menjadi prioritas 1 dan 2 | Sesuai. Penetapan sistem ditandai di dossier | ✅ |
| 7.4 | Opsi yang tidak dinilai AI mendapat 85% dari skor utama (dibulatkan) | Sesuai | ✅ |
| 7.5 | Penilaian memakai ringkasan persyaratan tanpa bobot | Sesuai | ✅ |
| 7.6 | — (Bagian 1 meminta 4 subskor, Bagian 7 tidak memakai kriteria) | 4 subskor diminta sekali lagi untuk opsi utama, tanpa bobot, sebagai rincian untuk HR. Skor utama tidak berubah. Keputusan pemilik produk, 18 November 2026 | ➕ |
| 7.7 | — | Kandidat hanya memilih 1 prioritas: prioritas 2 diisi sistem dari skor tertinggi berikutnya | ➕ |
| 7.8 | — | Prioritas 1 gagal dinilai: lamaran tetap "Belum dinilai", karena 85% dari skor yang tidak ada tidak bisa dihitung | ➕ |

## Yang masih bisa dikerjakan

| Poin | Pekerjaan | Butuh keputusan? |
| :-- | :--- | :--- |
| 4.7 | Lengkapi kode PT dan cek 45 pasangan nama mirip yang belum digabung (`data/kampus/kampus_impor_catatan.md`) | Tidak; kode PT menunggu data PDDIKTI |
