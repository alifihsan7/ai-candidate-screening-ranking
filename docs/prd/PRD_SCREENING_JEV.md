# PRD — Screening & Peringkat Kandidat dengan Jev (TypeSafe)

| | |
| :--- | :--- |
| Produk | AI Candidate Screening & Ranking — Web Recruitment TIG |
| Status | Disetujui: mengikuti Rule Screening apa adanya |
| Tanggal | 15 November 2026 |
| Patokan | `Rule Screening CV - TIG.pdf` (versi ringkas untuk peneliti, Bagian 1–7) |
| Dokumen terkait | `docs/audit/AUDIT_RULE_SCREENING_CV_TIG.md` (temuan R-xx tetap berlaku sebagai catatan risiko, bukan perubahan aturan) |

## 1. Keputusan

Pemilik produk memutuskan **aturan diikuti apa adanya**. PRD versi sebelumnya mengusulkan arsitektur hybrid (skor akhir dihitung rumus, kampus dicocokkan lewat ID master, fallback 85% diganti "Belum dinilai"). Usulan itu dibatalkan. Bagian aturan yang dipakai:

| Aturan | Diterapkan sebagai |
| :--- | :--- |
| Bagian 1: alur unggah CV → ekstraksi → kandidat meninjau → penilaian AI → keputusan HR | Alur aplikasi. Pemilihan lowongan terjadi di portal sebelum alur ini (Bagian 3) |
| Bagian 2: skor akhir ditentukan model AI; bobot hanya pedoman | Pertanyaan `skor_akhir` ke Jev; bobot lowongan disebut di instruksinya |
| Bagian 4: kampus dicocokkan ke daftar tier oleh model AI | Nama kampus dikirim ke Jev dan dinilai dengan pertanyaan `tier_kampus` |
| Bagian 6: kategori hanya untuk tampilan; status diubah manual oleh HR | Kategori dihitung dari skor; endpoint ubah status; tidak ada perubahan otomatis |
| Bagian 7: semua opsi dinilai; prioritas; fallback 85%; ringkasan persyaratan tanpa bobot | Satu permintaan Jev per opsi, berjalan paralel; logika prioritas dan fallback di kode |

Model AI yang dipakai adalah **Jev** dari TypeSafe (`typesafe-sdk`).

## 2. Hal yang tidak diikuti persis

| Aturan | Kendala atau keputusan | Penanganan |
| :--- | :--- | :--- |
| Bagian 1 poin 2: CV hasil scan/gambar tidak dapat dibaca, kandidat mengisi manual | **Penyimpangan yang disengaja** (keputusan pemilik produk, 15 November 2026). Banyak CV desain (misalnya ekspor Canva yang dikompres) berupa gambar tanpa teks | CV gambar dibaca dengan OCR lokal (Docling + Tesseract). Kandidat diberi catatan bahwa CV dibaca dengan OCR dan tetap meninjau semua isian. Bila OCR pun gagal, kandidat diminta mengisi manual |
| Bagian 1 poin 4: hasil berupa ringkasan, kelebihan, dan kekurangan dari model AI | Jev tidak menghasilkan teks; hanya menjawab `score`, `choice`, `noul` | Hybrid (keputusan pemilik produk, 18 November 2026). Jev memberi semua angka dan menilai tiap kompetensi kunci dan kualifikasi (`noul`); kode menyusun temuan dari jawaban itu. Model AI generatif (`LLM_MODEL`) lalu menulis ulang temuan menjadi ringkasan, kelebihan, dan kekurangan, tanpa boleh mengubah angka. Bila penulis mati, gagal, atau tulisannya tidak lolos pengecekan (bagian 7a), dipakai kalimat susunan kode. Dossier menyebut siapa yang menulis |
| Bagian 7: opsi lain mendapat "alasan singkat" | Sama | Jev memilih faktor ringkasan persyaratan yang paling sesuai dan paling kurang sesuai (`choice`); kode menyusun alasannya |
| Bagian 2: bobot diatur admin; Bagian 4: tier kampus diisi HR | **Penyimpangan yang disengaja** (keputusan pemilik produk, 18 November 2026). Orang yang mengatur lowongan dan yang menyeleksi kandidat sama, jadi pembedaan peran hanya menambah langkah | Peran admin digabung ke HR; hanya ada satu peran, `hr` (migrasi 6 mengubah akun admin lama menjadi hr). HR membuka daftar kandidat, kelola lowongan (termasuk bobot dan tier kampus), dan daftar kampus. Perubahan lowongan belum dicatat siapa pelakunya |
| Bagian 3: pilihan pendidikan minimum SMA/SMK, D3, S1, S2, semua jenjang | **Penyimpangan yang disengaja** (keputusan pemilik produk, 18 November 2026). D4 dan S1 setara (jenjang 6 KKNI), dan S3 tidak merugikan pelamar mana pun | Pilihan S1 ditulis "D4/S1" agar lulusan D4 tetap punya pilihan yang setara, dan ada tambahan S3 |
| Bagian 3: persyaratan pengalaman hanya angka bulan | **Tambahan yang disengaja** (permintaan pemilik produk, 19 November 2026). Pelamar perlu tahu pengalaman seperti apa yang dicari, bukan hanya lamanya | Field `experience_requirements` (daftar poin) di lowongan, disimpan di JSON lowongan tanpa migrasi. Hanya tampilan: tidak dikirim ke Jev dan tidak mengubah skor. Ikut dicek peringatan data terlarang |
| Bagian 2/3: IPK dibandingkan dengan IPK minimum lowongan | **Penyimpangan yang disengaja** (keputusan pemilik produk, 19 November 2026). SMA/SMK tidak punya IPK, dan mewajibkannya memaksa pelamar mengarang angka (G-02) | `gpa` boleh kosong hanya bila jenjang SMA/SMK; jenjang lain tetap wajib (divalidasi di skema). Kolom `ipk` tidak dikirim ke Jev bila kosong, dan pertanyaan pendidikan menyebut IPK kosong bukan kekurangan |
| Bagian 3: semua kualifikasi diperlakukan sama sebagai bahan pertimbangan | **Tambahan yang disengaja** (permintaan pemilik produk, 19 November 2026). Lowongan memuat poin "nilai tambah" yang tidak boleh menghukum kandidat bila tidak dimiliki | Kualifikasi berawalan "Nilai tambah:" (tanpa kolom baru; fungsi `bonus_text`) ditanyakan ke Jev sebagai bonus, dan instruksi skor keahlian serta skor posisi menyebut bahwa bonus hanya boleh menaikkan penilaian. Kode tidak pernah menampilkan nilai tambah sebagai kekurangan. Item berawalan "Tanggung jawab:" hanya tampilan untuk pelamar: tidak ditanyakan ke Jev, tidak ada di konteks persyaratan, dan tidak masuk temuan (fungsi `is_duty`, `scored_qualifications`). Di form admin Kualifikasi tetap satu kolom; saat teks lowongan ditempel, judul "Tanggung jawab" dan "Nilai tambah" memasang awalannya otomatis, jadi pengguna tidak perlu mengetik awalan. Rubrik rule-v7 |
| Bagian 1: alur dimulai dari unggah CV; akun pelamar tidak diatur | **Tambahan yang disengaja** (keputusan pemilik produk, 18 November 2026). Pelamar perlu memantau tahap lamarannya, dan pembacaan CV (Docling, Gemini) tidak dibuka untuk pengunjung anonim | Halaman depan memilih portal pelamar atau HR/admin. Pelamar wajib masuk akun sebelum membaca CV dan mengirim lamaran; daftar lowongan tetap terbuka. Akun pelamar terpisah dari akun HR/admin (tabel, cookie, dan route sendiri). Di "Lamaran Saya" pelamar hanya melihat posisi dan tahap, tanpa skor, ringkasan, kelebihan, atau kekurangan. Akun tidak ikut ke Jev maupun Gemini (bagian 6) |
| Bagian 2 dan 4: bobot dan tier kampus | **Tambahan yang disengaja** (keputusan pemilik produk, 19 November 2026). Bahan penilaian tidak boleh diketahui pelamar, dan situs sekarang terbuka di internet | `GET /api/v1/vacancies` dan `/vacancies/{id}` membuang `weights` dan `campus_tiers` dari jawabannya. Tampilan Recruiter memakai `/api/v1/admin/vacancies` yang tetap lengkap. Daftar lengkap yang disembunyikan dari pelamar ada di breakdown 1.7 |
| Bagian 5: data yang tidak dipakai menilai | **Tambahan yang disengaja** (keputusan pemilik produk, 19 November 2026). Rule hanya melarang data itu dipakai menilai, tidak mengatur siapa yang boleh melihatnya | `GET /api/v1/dossiers/{id}/form` (khusus Recruiter) mengembalikan formulir yang dikirim pelamar beserta nama, kontak, tanggal lahir, jenis kelamin, dan agama (di dalam `contact`), dan mencatat setiap pembukaan. Catatan akses ada di `contact_access_log` (kolom `kind`, migrasi 8; nilai `sensitif` hanya ada di catatan lama). Kunci kontak lama di Detail Kandidat dihapus; rute lama `/hr/contact/{id}` dihapus, kontak kini hanya lewat formulir |
| Bagian 1 poin 4: hasil penilaian untuk HR | **Tambahan yang disengaja** (permintaan pemilik produk). Recruiter perlu melihat dasar skor | Endpoint `GET /api/v1/dossiers/{id}/assessment` (khusus Recruiter) menyusun jawaban Jev yang sudah tersimpan di catatan penilaian: skor per kriteria dengan keterangan level, tier kampus, status tiap kompetensi dan kualifikasi, serta keyakinan dan sebaran peluang. Jev tidak menghasilkan teks alasan, jadi tidak ada "penalaran" yang dikarang; yang tampil hanya jawaban aslinya. Tampil di Detail Kandidat, tidak di portal pelamar |
| Bagian 1 dan 2: kemampuan bahasa, contoh TOEFL/IELTS/TOEIC | **Tambahan yang disengaja** (permintaan pemilik produk, 19 November 2026). Pelamar bisa punya sertifikasi lain (misalnya JLPT, HSK, DELF) yang tidak masuk tiga pilihan baku, dan hasilnya sering berupa level huruf (N2, B2) | `LanguageCertification` mendapat `test_name` dan `level` (teks, maksimal 20 karakter), hanya berlaku untuk jenis `OTHER`; `score` jadi opsional untuk `OTHER` dengan syarat skor atau level terisi (jenis baku tetap wajib skor). Dikirim ke Jev sebagai `nama_tes`, `skor`, `level_tes` (daftar izin `ALLOWED_STATE_SCHEMA`) hanya bila terisi, sehingga masukan penilaian lama tidak berubah. Rubrik tidak diubah (`rule-v8`). Nama wajib diisi hanya di formulir, tidak di server, supaya data lama tetap terbaca. Level teks bebas, belum ada daftar pilihan per sertifikasi. Ekstraksi AI (`ekstraksi-cv-v4`) mengisi jenis ini dengan pengaman G-02 (nama dan hasil wajib ada di teks CV); pembaca cadangan tanpa AI belum |
| Bagian 1: unggah CV hanya untuk diisi otomatis | **Tambahan yang disengaja** (permintaan pemilik produk, 20 November 2026). Recruiter perlu melihat CV aslinya, dan pelamar perlu melihat apa yang sudah mereka kirim | Tabel `cv_files` (migrasi 9): isi berkas dienkripsi dengan `pgp_sym_encrypt_bytea` memakai `PII_ENCRYPTION_KEY`, disimpan permanen. `/extract-draft` menyimpan berkas dan mengembalikan `cv_token` di draf; `/candidates/submit` dan `/submit-multi` menautkannya ke lamaran hanya bila milik pelamar yang sama dan belum terpakai. Berkas yang tidak tertaut dibuang setelah 24 jam, disapu saat ada unggahan berikutnya. Batas 10 MB. Unduhan Recruiter dan pelamar tidak dicatat (keputusan pemilik produk), berbeda dengan pembukaan kontak. Respons unduhan memakai `Content-Disposition: attachment`, `nosniff`, dan `no-store`. CV hanya dibaca server untuk ekstraksi; Jev dan Gemini tidak menerima berkas. Lamaran lama tidak punya CV tersimpan |
| Bagian 2 dan 3: pengelolaan lowongan hanya buat dan ubah | **Tambahan yang disengaja** (permintaan pemilik produk, 20 November 2026). Lowongan uji dan lowongan yang sudah tidak dipakai perlu bisa disingkirkan tanpa akses database | `JobPositionRequirement.is_archived` (bawaan false). `POST /admin/vacancies/{id}/archive` (`archived` true atau false) menutup dan menyembunyikan; `PUT` pada lowongan terarsip ditolak 409. `DELETE /admin/vacancies/{id}?confirm_title=` menghapus lowongan dan semua lamarannya dalam satu transaksi (`delete_for_vacancy`), menolak bila nama tidak sama (422) atau lowongan program sudah punya lamaran (409). Tidak ada pemulihan otomatis setelah hapus; pemulihan hanya dari backup database |
| Bagian 5: media sosial tidak dipakai menilai | **Tambahan yang disengaja** (umpan balik TIG, 7 Desember 2026). Recruiter perlu membuka GitHub, LinkedIn, atau portofolio pelamar, dan sebagian besar CV mencantumkannya | `QuarantinedPersonalInfo.social_media_links` (sudah ada, sebelumnya tidak terisi) diisi dari CV oleh `src/ingestion/profile_links.py` dan bisa diubah pelamar di formulir. Validasi server: paling banyak 5, http(s), tanpa spasi, maksimal 300 karakter; tanpa skema ditambah `https://`. Disimpan di `candidate_pii` yang terenkripsi, tanpa migrasi. Sanitizer tetap membuangnya dari data penilaian, jadi Jev dan Gemini tidak menerimanya dan skor tidak berubah. Tampil di `contact` pada `/dossiers/{id}/form` dan formulir milik pelamar |
| Bagian 1: unggah CV hanya untuk diisi otomatis (lanjutan) | **Tambahan yang disengaja** (umpan balik TIG, 7 Desember 2026). Recruiter perlu membuka CV langsung dari Detail Kandidat | `GET /dossiers/{id}/cv-info` (khusus Recruiter) memberi nama, jenis, dan ukuran CV atau `null`. `?inline=true` pada rute unduhan Recruiter dan pelamar membuka PDF di browser dengan `Content-Disposition: inline` dan `Content-Security-Policy: sandbox`; DOCX tetap `attachment`. Melihat tidak dicatat, sama dengan unduhan |

## 3. Alur

1. Kandidat datang dari portal rekrutmen lewat tautan lowongan (`/?vacancy=<ID>`) dan langsung masuk ke unggah CV. Layar daftar lowongan di aplikasi hanya simulasi portal untuk demo.
2. Unggah CV (opsional), PDF atau Word. Sistem mengisi draf formulir (Bagian 4a). Kolom yang tidak ditemukan di CV dibiarkan kosong; sistem tidak mengisi nilai karangan.
3. Kandidat meninjau, melengkapi, dan mengirim formulir. Pada lowongan program, kandidat boleh memilih urutan prioritas posisi.
4. Sistem memisahkan data pribadi, menyimpan lamaran, dan menilai dengan Jev di latar. Selama penilaian berjalan atau bila gagal, lamaran berstatus "Belum dinilai".
5. HR melihat skor dan penjelasan, mengurutkan dan memfilter, meminta penilaian ulang, dan mengubah status secara manual: Seleksi → Asesmen → Interview → SPK, atau Ditolak.

## 4a. Pembacaan CV dan pengisian formulir

Prinsip: kode membaca berkas dan memecah bagian; AI generatif menyusun isian dari bagian non-pribadi dan setiap nilainya wajib ada di teks CV; Jev memutuskan hal yang butuh pemahaman makna. Jev tidak menghasilkan teks, jadi tidak dipakai untuk "membaca" CV.

| Langkah | Oleh | Cara |
| :--- | :--- | :--- |
| Membaca PDF | Kode (Docling) | Model layout memisahkan kolom dan bagian CV, menghasilkan teks berjudul bagian. Berjalan di server |
| CV gambar/scan | Kode (Docling + Tesseract, bahasa Inggris dan Indonesia) | OCR hanya bila halaman hampir tanpa teks tetapi berisi gambar. Berjalan di server; CV tidak dikirim ke pihak luar |
| Cadangan | Kode (PyMuPDF, Tesseract langsung) | Bila Docling dimatikan (`CV_READER=basic`) atau gagal. Kurang baik untuk layout dua kolom |
| Memecah bagian dan mengambil nilai | Kode | Kontak, nama, pendidikan (institusi, jenjang, jurusan, IPK, tahun), pengalaman (jabatan, perusahaan, rentang tanggal → durasi bulan, uraian), keahlian, sertifikat bahasa (pola longgar: "TOEFL-ITP with 547", "TOEFL ITP (2022): 550", "IELTS overall 6.5", dengan rentang skor wajar), gaji bila ditulis. Kota domisili hanya bila tertulis ("Domisili: X", "based in X", atau alamat dengan "Kota/Kab. X"); tidak ditebak dari kampus atau kantor |
| Menyusun isian pendidikan, pengalaman, proyek, keahlian, bahasa | AI generatif (`CV_EXTRACTOR_MODEL`, bawaan sama dengan `LLM_MODEL`), kode sebagai cadangan | Bagian pengalaman, pendidikan, keahlian, sertifikat, bahasa, dan proyek dikirim berlabel; sisa teks (kepala, profil, organisasi, penghargaan, dan bagian yang judulnya tidak dikenali) ikut sebagai `teks_cv`, agar isi CV tidak hilang karena judul yang tidak dikenali (keputusan pemilik produk, 19 November 2026; sebelumnya hanya bagian yang dikenali). Bagian kontak tidak pernah dikirim. Kontak, nama kandidat, dan baris tanggal lahir, agama, jenis kelamin, status pernikahan, serta alamat dihapus; frasa usia di tengah kalimat ("27-year-old", "berusia 25 tahun") dihapus; baris pendek yang hanya berisi jenis kelamin, agama, status nikah, atau kewarganegaraan dibuang; tanggal lengkap di `teks_cv` dibuang. Judul bagian dikenali dari daftar kata kunci dan akar kata ("WORK EXPERIENCES", "Riwayat Pekerjaan", "Technical Skills & Tools", "SEMINAR, TRAINING & CERTIFICATION"); semua kata judul harus kata judul, sehingga baris seperti "INTERNSHIP IN TELKOM INDONESIA" tidak dianggap judul. Diuji lokal pada 19 CV nyata (`scripts/cv_eval.py`): porsi kata CV yang sampai ke model naik dari rata-rata 72% ke 89%, tanpa nama, kontak, alamat, usia, tanggal lengkap, atau baris jenis kelamin/agama/status yang lolos. Model menjawab JSON isian formulir. Setiap nilai dicek ada di teks CV (G-02): teks harus muncul berurutan dengan toleransi salah ketik/OCR kecil (kemiripan kata ≥ 0,8, kata ≥ 4 huruf), uraian minimal 85% katanya ada, angka (IPK, tahun, skor tes) harus tertulis, tahun pada tanggal kerja harus tertulis. Bagian yang dijawab model dipakai apa adanya, tidak dicampur dengan hasil pembaca kode (keputusan pemilik produk, 19 November 2026); bagian yang tidak dijawab model tetap dari pembaca kode. Nilai yang tidak terbukti dikosongkan; entri tanpa nilai terbukti dibuang. Durasi dihitung kode dari tanggal yang disalin model. Bila model gagal atau CV tidak punya judul bagian, dipakai hasil kode. Kandidat diberi catatan bahwa isian dibantu AI, dan daftar kolom penting yang tidak ditemukan di CV (misalnya gaji, IPK, uraian pekerjaan) supaya diisi sendiri. Log hanya mencatat nama bagian dan jumlah nilai yang terisi/dibuang per kolom, tanpa isi CV |
| Apakah entri pengalaman benar pekerjaan | Jev (`noul`) | Entri yang kemungkinan organisasi, proyek, atau pendidikan diberi catatan untuk kandidat; tidak dihapus otomatis |
| Jenjang pendidikan | Jev (`choice`), kode sebagai cadangan | Jawaban Jev dipakai bila keyakinannya ≥ 0,6 |

Pengecekan Jev selalu berjalan saat CV dibaca. Data yang dikirim melewati gerbang data pribadi dengan daftar izin sendiri (entri pengalaman dan potongan teks pendidikan; nama, kontak, dan pola kontak dihapus).

Master daftar kampus (Rule Bagian 4) dipakai hanya untuk saran isian: kolom kampus di formulir dan daftar tier di menu admin menyarankan nama resmi saat kandidat atau admin mengetik nama atau singkatan. Teks bebas tetap diizinkan. Pencocokan kampus kandidat dengan daftar tier tetap dilakukan Jev saat penilaian (`tier_kampus`). Isi awal berasal dari kamus singkatan di kode (45 kampus); daftar resmi PDDIKTI diimpor admin lewat CSV (`kode_pt,nama,singkatan`).

## 4. Penilaian lowongan reguler

Satu permintaan Jev per lamaran. `state` berisi data formulir yang lolos gerbang data pribadi (Bagian 6). Instruksi hanya berisi persyaratan lowongan.

| Pertanyaan | Jenis | Isi |
| :--- | :--- | :--- |
| `skor_keahlian` | `score`, 5 level | Kesesuaian keahlian dan kemampuan bahasa (termasuk TOEFL/IELTS/TOEIC) dengan kualifikasi dan kompetensi kunci |
| `skor_pengalaman` | `score`, 5 level | Relevansi bidang, lingkup, durasi, kedalaman. Untuk fresh graduate pada posisi junior: potensi dan proyek relevan. Status fresh graduate diambil dari centang di formulir (`lulusan_baru`) |
| `skor_pendidikan` | `score`, 5 level | Jenjang dan IPK terhadap syarat minimum, relevansi jurusan, dan tier kampus bila berlaku |
| `skor_preferensi` | `score`, 5 level | Gaji terhadap rentang, domisili terhadap lokasi dan model kerja, kesiapan ditempatkan |
| `skor_akhir` | `score`, 5 level | Kecocokan keseluruhan; bobot empat kriteria disebut sebagai pedoman |
| `tier_kampus` | `choice` | Tier 1 / Tier 2 / Tier 3 / di luar daftar. Hanya bila lowongan reguler dan daftar tier diisi |
| `kompetensi_i`, `kualifikasi_i` | `noul` | Apakah kandidat menguasai/memenuhi butir itu; dasar kelebihan dan kekurangan |

Hasil:

- Subskor = nilai harapan Jev dibagi level tertinggi × 100.
- Skor akhir = nilai harapan `skor_akhir` dibagi level tertinggi × 100, dibulatkan setengah ke atas, bilangan bulat 0–100. **Tidak** dihitung dari subskor.
- Kategori: Tinggi ≥ 80, Sedang 50–79, Rendah < 50, Belum dinilai bila skor belum ada.
- Kelebihan: subskor tertinggi dan butir dengan peluang `noul` ≥ 0,6. Kekurangan: subskor terendah dan butir dengan peluang < 0,4.

## 5. Penilaian lowongan program (multi-posisi)

- Opsi posisi satu program ditandai dengan `program_id` yang sama, dalam urutan konfigurasi.
- Kandidat dinilai terhadap semua opsi sekaligus: satu permintaan Jev per opsi, dijalankan paralel. Pertanyaan: `skor_posisi` (`score`, 5 level), `faktor_terkuat` dan `faktor_terlemah` (`choice`), memakai ringkasan persyaratan (pendidikan, IPK, kompetensi kunci, kualifikasi, jurusan), tanpa bobot kriteria. Tier kampus tidak dipakai dan nama kampus tidak dikirim.
- Kandidat memilih prioritas: skor utama = skor prioritas pertama. Bila hanya satu pilihan, prioritas 2 ditetapkan sistem dari skor tertinggi berikutnya.
- Kandidat tidak memilih: dua skor tertinggi menjadi prioritas 1 dan 2. Seri diputus urutan konfigurasi. Penetapan sistem ditandai di dossier.
- Opsi yang tidak mendapat penilaian dari Jev (permintaan gagal atau jawaban tidak lengkap) mendapat round(0,85 × skor utama), ditandai fallback.
- Bila skor utama sendiri tidak tersedia (pilihan prioritas pertama gagal, atau semua opsi gagal), lamaran "Belum dinilai". Aturan tidak mengatur kasus ini; 85% dari skor yang tidak ada tidak bisa dihitung.
- Subskor 4 kriteria (Bagian 1) untuk opsi utama: setelah opsi utama ditentukan, satu permintaan Jev lagi berisi empat pertanyaan subskor memakai persyaratan lengkap opsi itu, tanpa bobot dan tanpa tier kampus. Subskor hanya rincian untuk HR; skor utama tetap dari `skor_posisi` (Bagian 7). Keputusan ini menyelesaikan pertentangan Bagian 1 (setiap hasil berisi 4 subskor) dan Bagian 7 (program dinilai dari ringkasan persyaratan tanpa bobot). Bila permintaan rincian gagal, skor utama tetap berlaku dan ringkasan menyebut rincian belum tersedia; HR dapat meminta penilaian ulang.

## 6. Data pribadi

Rule Bagian 5: usia/tanggal lahir, jenis kelamin, agama, kontak (email/HP), dan media sosial tidak digunakan dalam penilaian. Penerapannya:

- Data ke Jev disusun dari daftar izin: status fresh graduate (centang formulir), pendidikan (jenjang, jurusan, IPK, dan nama kampus hanya bila tier kampus dinilai), pengalaman (perusahaan, jabatan, durasi bulan, uraian), proyek (nama, peran, teknologi), keahlian, bahasa (jenis tes, skor), preferensi (gaji, kota domisili, kesiapan ditempatkan).
- Nama, tanggal lahir, jenis kelamin, agama, kontak, media sosial dan tautan profil/portofolio, alamat, foto, tahun lulus, tanggal mulai/selesai kerja, URL proyek, dan tahun sertifikat tidak dikirim. Sebagian tidak disebut aturan, tetapi juga tidak dipakai menilai, dan tahun lulus serta tanggal kerja dapat menunjukkan usia.
- **Draf formulir di browser:** agar refresh tidak menghapus isian (permintaan pemilik produk, 19 November 2026), isian formulir lamaran yang belum terkirim disimpan di `sessionStorage` browser pelamar. Isinya data pribadi, sehingga hanya hidup selama tab terbuka, hanya dipulihkan untuk pelamar yang sama, dan dihapus saat keluar atau lamaran terkirim. Berkas CV tidak disimpan. Server tidak menyimpan draf.
- Teks bebas dibersihkan dari email, nomor telepon, URL, NIK, dan akun media sosial.
- Uji otomatis mencegat permintaan HTTP ke Jev dan gagal bila ada kolom atau nilai terlarang.
- **Akun pelamar:** email disimpan hanya sebagai sidik HMAC dan sandi di-hash scrypt. Sandi pelamar minimal 8 karakter, dengan huruf besar, huruf kecil, dan angka; server dan form daftar memeriksa syarat yang sama. Sandi akun Recruiter dibuat lewat CLI dengan syarat minimal 8 karakter (diturunkan dari 10 atas keputusan pemilik produk, 19 November 2026). Saat mendaftar, pelamar wajib mencentang persetujuan pemrosesan data; server menyimpan versi teks yang disetujui dan waktunya (`applicants.consent_version`, `consent_at`, migrasi 7) dan menolak versi yang tidak sama. Teks persetujuan masih draf dan belum diperiksa tim hukum. Nama akun disimpan tanpa enkripsi; enkripsi ditunda dan dikerjakan bersama cadangan database. Akun belum punya reset sandi, hapus akun, atau masa simpan.

## 7. Catatan penilaian dan penilaian ulang

- Setiap permintaan Jev disimpan sebagai catatan: waktu, nama model yang diminta dan yang menjawab, versi pertanyaan (`rule-v4`), salinan persyaratan lowongan, sidik data masukan, dan seluruh jawaban Jev. Catatan tidak menyimpan isi formulir.
- Masukan yang sama (data, persyaratan, model, versi pertanyaan) mengembalikan catatan tersimpan tanpa memanggil Jev lagi.
- Penilaian ulang oleh HR selalu memanggil Jev lagi dan menambah catatan baru; catatan lama tetap ada. Aturan menyebut hasil penilaian ulang boleh sedikit berbeda.
- Penilaian ulang dan perubahan skor tidak mengubah status kandidat.

## 7a. Penulis ringkasan (AI generatif)

- Berjalan setelah Jev selesai dan skor tersedia; tidak berjalan untuk lamaran "Belum dinilai".
- Masukan: posisi, skor akhir, kategori, subskor, temuan kelebihan dan kekurangan dari kode, persyaratan lowongan, skor opsi program (bila ada), dan data kandidat yang sama dengan `state` Jev (daftar izin data pribadi), **tanpa** nama kampus.
- Instruksi: tidak menilai ulang atau menambah angka; kelebihan dan kekurangan hanya dari temuan; boleh menyebut bukti dari data kandidat; tidak menyebut nama, usia, jenis kelamin, agama, status pernikahan, penampilan, kontak; tidak memberi rekomendasi terima/tolak.
- Pengecekan keluaran sebelum dipakai: JSON dengan `ringkasan`, `kelebihan`, `kekurangan` (maks. 5 butir); tidak ada pola kontak; tidak ada kata yang menyinggung data terlarang Rule Bagian 5; setiap angka harus ada di masukan (dengan konversi bulan→tahun dan rupiah→juta). Gagal satu saja = kalimat kode dipakai, kejadian dicatat di log tanpa isi teks.
- Penyedia diatur lewat format OpenAI chat completions, sehingga bisa berpindah tanpa ubah kode. Saat ini: Gemini 3.8 Flash lewat 9router lokal (`ag/gemini-3.8-flash`, akun Antigravity). **Catatan risiko:** jalur ini bukan API resmi berbayar, sehingga perlakuan data (dipakai melatih model atau tidak) dan ketersediaan tidak dijamin. Untuk data pelamar sungguhan disarankan API resmi Gemini (`https://generativelanguage.googleapis.com/v1beta/openai`, model `gemini-3.8-flash`). Lihat K-10.

## 8. Konfigurasi dan operasi

| Hal | Ketentuan |
| :--- | :--- |
| `TYPESAFE_API_KEY` | Rahasia lingkungan di `.env`, tidak di repo |
| `JEV_MODEL` | Nama model tetap. Bila kosong dipakai `jev-latest` dengan peringatan, karena alias bisa berubah |
| Log | SDK mencatat isi permintaan pada level debug; level log produksi tidak boleh `debug` |
| `DATABASE_URL` | Database PostgreSQL `candidate_screening` di server yang sama (socket lokal). Bila kosong, data disimpan di memori dan hilang saat layanan dimulai ulang |
| `PII_ENCRYPTION_KEY` | Kunci enkripsi data pribadi (`pgp_sym_encrypt`). Wajib bila `DATABASE_URL` diisi. Kehilangan kunci = data pribadi tidak bisa dibuka |
| `CV_READER` | `basic` mematikan Docling (dipakai uji); selain itu Docling aktif |
| `LLM_BASE_URL` | Alamat API format OpenAI untuk penulis ringkasan, misalnya `http://127.0.0.1:20128/v1` (9router) atau `https://generativelanguage.googleapis.com/v1beta/openai`. Kosong = penulis mati, kalimat disusun kode |
| `LLM_MODEL` | Nama model, misalnya `ag/gemini-3.8-flash` (9router) atau `gemini-3.8-flash` (API resmi) |
| `LLM_API_KEY` | Rahasia di `.env`; kosong bila penyedia tidak memerlukan kunci |
| `LLM_TIMEOUT` | Batas waktu dalam detik, bawaan 60 |
| (nama lama) | `NARRATOR_BASE_URL`, `NARRATOR_MODEL`, `NARRATOR_API_KEY`, `NARRATOR_TIMEOUT` masih dibaca bila nama `LLM_*` kosong. Daftar lengkap ada di `.env.example` |
| `CV_EXTRACTOR_MODEL` | Model untuk ekstraksi CV di penyedia yang sama. Kosong = sama dengan `LLM_MODEL`. Production: `ag/gemini-3.8-flash-low` (biasanya 5–20 detik, versi bawaan sekitar 30 detik) |
| (tetap) | Batas waktu ekstraksi 30 detik. Bila penyedia gagal (timeout, koneksi, 5xx), ekstraksi berikutnya langsung memakai pembaca kode selama 2 menit tanpa memanggil penyedia. Teks Docling di-unescape (`&amp;` → `&`) sebelum diproses |
| `CV_EXTRACTOR_LLM` | `0` mematikan ekstraksi CV dengan AI generatif; ringkasan tetap jalan |
| Akun HR/admin | Dibuat dari terminal server: `python -m src.cli create-user --username <nama> --role admin`. Kata sandi diminta interaktif (minimal 8 karakter), di-hash dengan scrypt. Sesi berlaku 12 jam; 5 kali salah sandi dalam 15 menit mengunci sementara |
| Worker | Satu worker uvicorn (model Docling dimuat per worker, sekitar 0,8 GB) |

## 9. Keputusan yang masih terbuka

| ID | Keputusan | Status |
| :-- | :--- | :--- |
| K-06 | Apakah data kandidat boleh dikirim ke TypeSafe, dan dengan perjanjian apa (UU PDP, transfer ke luar negeri) | **Terbuka.** Penilaian selalu memakai Jev sejak 18 November 2026 (mesin rumus lama dan `SCORING_ENGINE` dihapus), jadi tanpa izin ini penilaian tidak punya cadangan |
| K-07 | Penyimpanan permanen untuk lamaran, catatan penilaian, dan riwayat status | **Selesai**: PostgreSQL `candidate_screening`; data pribadi terenkripsi di tabel terpisah. Masa simpan data (R-21) belum ditetapkan |
| K-08 | Autentikasi HR untuk dashboard dan kontak kandidat | **Selesai**: login HR/admin dengan sesi; dashboard, kontak, ubah status, dan penilaian ulang wajib login; setiap pembukaan kontak dicatat. Menu admin lowongan hanya untuk peran admin |
| K-10 | Penyedia AI generatif untuk penulis ringkasan dan ekstraksi CV, serta izin mengirim data kandidat (yang sudah disaring) ke sana | **Terbuka.** Sementara lewat 9router (akun Antigravity); disarankan API resmi berbayar sebelum dipakai untuk data pelamar sungguhan |
| K-09 | Skor kandidat setelah admin mengubah persyaratan atau bobot (aturan tidak mengatur) | Diterapkan: skor lama ditandai "usang" sampai dinilai ulang; admin dapat menilai ulang semua kandidat lowongan itu |

K-01 sampai K-05 dari PRD sebelumnya ditutup: semuanya mengikuti aturan.

## 10. Pertanyaan untuk TypeSafe

1. Batas jumlah pertanyaan dan ukuran masukan per permintaan. (Sudah diketahui dari uji nyata: pertanyaan `score` paling banyak 10 level.)
2. Apakah jawaban untuk masukan yang sama selalu identik.
3. Mutu pada teks bahasa Indonesia dan campuran Indonesia–Inggris.
4. Nama model tetap yang bisa dipakai menggantikan `jev-latest`, dan kebijakan penghentian model.
5. Harga, batas laju permintaan, dan jaminan ketersediaan.
6. Lokasi pemrosesan, masa simpan data, dan apakah data dipakai untuk melatih model.

## 11. Status implementasi

| Bagian | Status |
| :--- | :--- |
| Ekstraksi CV tanpa nilai karangan | Selesai |
| Pembacaan CV dengan Docling, OCR untuk CV gambar, pengecekan Jev atas isian | Selesai |
| Gerbang data pribadi dan uji kebocoran | Selesai |
| Penilaian reguler dan program dengan Jev | Selesai, diuji dengan respons Jev tiruan; belum ada panggilan nyata |
| "Belum dinilai", penilaian di latar, penilaian ulang, ubah status manual | Selesai |
| Lowongan dari tautan portal | Selesai |
| Uji coba dengan kunci API nyata (data sintetis) | Belum |
| Basis data PostgreSQL, data pribadi terenkripsi, riwayat status | Selesai |
| Login HR/admin, endpoint HR terlindungi, log akses kontak | Selesai |
| Menu admin lowongan: persyaratan, bobot (wajib 100%), Target Pendidikan, opsi program, buka/tutup | Selesai |
| Skor "usang" saat persyaratan berubah, nilai ulang semua kandidat satu lowongan | Selesai |
| Peringatan kata bias di persyaratan (usia, gender, agama, status pernikahan, penampilan) | Selesai (peringatan, tidak menolak) |
| Master daftar kampus: saran isian, kelola dan impor CSV oleh admin | Selesai (isi awal 45 kampus; daftar resmi PDDIKTI belum diimpor) |
| Ekstraksi CV dengan AI generatif, cek nilai harus ada di CV, cadangan pembaca kode | Selesai (diuji dengan respons tiruan dan dicoba ke Gemini 3.8 Flash dengan CV sintetis) |
| Ringkasan, kelebihan, kekurangan ditulis AI generatif dengan pengecekan dan cadangan kalimat kode | Selesai (diuji dengan respons tiruan dan dicoba ke Gemini 3.8 Flash dengan data sintetis) |
| Kelola akun HR/admin lewat web | Belum (masih lewat terminal) |

## 12. Perbaikan lokal 19 November 2026 setelah penelusuran skor

Belum di-deploy. Atas instruksi pemilik untuk melanjutkan perbaikan otomatis: rubrik `rule-v8` menyamakan lima label skor keseluruhan dan subskor agar jangkar semantiknya konsisten; skor akhir tetap keputusan Jev sesuai Rule 2.5. Ini kalibrasi rubrik, bukan rumus atau penambahan poin. Konteks pengalaman kini menyertakan kompetensi dan kualifikasi, dan instruksi bonus/fresh graduate konsisten pada penilaian keseluruhan reguler. Catatan lama tetap dinormalisasi dari legend masing-masing, sehingga angka historis tidak berubah.

Ekstraksi `ekstraksi-cv-v3`: tanggal rinci pekerjaan diutamakan; rentang tahun tanpa bulan tidak diubah menjadi durasi yang tampak pasti. Kandidat melengkapi durasi sebelum submit (validasi tetap). Grounding mencocokkan pasangan tanggal dengan rentang yang tertulis, dengan toleransi nama bulan. Ini belum membuktikan hubungan setiap tanggal dengan pekerjaan pada layout yang terpecah; kandidat tetap memeriksa. Label peran murni disaring dari keahlian pada jalur model dan pembaca kode.

Koreksi pemilik: untuk testing sekarang IPK dan gaji mengikuti `data/Laporan_TIG_Tabel.pdf`. Gaji semua Rp8 juta; IPK mengikuti CV atau asumsi spesifik yang dicatat laporan, bukan otomatis 3,00 untuk semua. Validasi wajib IPK/gaji tidak berubah. Acuan privat 19 CV ada di `cv_uji/acuan_testing_tabel_teman.json`; laporan bukan ekspor formulir lengkap, sehingga persamaan IPK/gaji tidak membuktikan seluruh input sama. Contoh 3585: teman memasukkan satu pendidikan dan satu pengalaman, sistem kita tiga pendidikan dan delapan pengalaman.

Uji sensitivitas skala: `scripts/evaluate_rubric_scale.py` menyiapkan profil sintetis; hanya dengan `--live` profil dikirim ke TypeSafe. Membandingkan label 10 dan 5 level, seluruh instruksi lain memakai rubrik saat ini dan dibuat identik antarvarian. Urutan dibalik setiap pengulangan. Hasil disimpan di `data/rubric_scale_synthetic.json`. Ini bukan perbandingan seluruh rule-v7 versus rule-v8 atau pembuktian akurasi pada 19 kandidat nyata. Tidak menulis database.

Validasi lanjutan: seluruh tes Python **220 lulus, 11 dilewati** (Docling opt-in dan PostgreSQL). Tidak ada perubahan frontend. Uji Jev nyata memakai tiga profil sintetis, dua pengulangan per skala (12 panggilan; model jawaban `jev-1.14.0`; total 27.724 token). Rata-rata skor:

| Profil sintetis | 10 label lama | 5 label baru |
| --- | ---: | ---: |
| Backend | 56,72 | 66,12 |
| Backend + testing | 65,44 | 74,25 |
| Tidak relevan | 18,84 | 22,75 |

Hanya label skala yang dibedakan; konteks rubrik sama. Urutan ketiga profil tetap. Sampel kecil ini mendukung adanya pengaruh skala, tetapi bukan bukti semua selisih skor 19 CV disebabkan skala. **19 CV nyata belum dinilai ulang**; tabel pembanding sudah dijadikan acuan IPK/gaji, belum menyalin seluruh input teman atau mengubah database production. Tidak ada deploy/restart/build frontend.
