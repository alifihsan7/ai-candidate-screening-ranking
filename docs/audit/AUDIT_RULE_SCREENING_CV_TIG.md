# Audit Aturan Screening CV & Penilaian Kandidat — Web Recruitment TIG

| | |
| :--- | :--- |
| Dokumen yang diaudit | `Rule Screening CV - TIG 2.pdf` ("versi ringkas untuk peneliti", 2 halaman, 7 bagian) |
| Tanggal audit | 15 November 2026 |
| Pembanding | Kode repo ini pada commit `666aa0f` dan `docs/spec/01_TIG_RECRUITMENT_SPEC.md` |
| Dokumen turunan | `docs/prd/PRD_SCREENING_JEV.md` |

## 1. Kesimpulan

Aturan ini sudah benar pada tiga hal yang paling penting: penilaian memakai data formulir yang sudah ditinjau kandidat (bukan file CV), tidak ada penolakan otomatis, dan atribut demografis dikeluarkan dari penilaian.

Kelemahannya ada pada bagian yang menentukan skor. Aturan menyerahkan skor akhir, penerapan bobot, dan pencocokan kampus sepenuhnya kepada model AI tanpa rumus, tanpa versi, dan tanpa jejak audit. Akibatnya bobot yang diatur admin tidak dijamin berpengaruh, skor bisa berubah saat dinilai ulang, dan HR tidak punya cara membuktikan mengapa kandidat A di atas kandidat B.

Lima temuan yang harus diputuskan sebelum membangun apa pun:

1. **R-01** — Skor akhir tidak dapat direproduksi dan bobot hanya "pedoman".
2. **R-13** — Fallback 85% menghasilkan skor yang tidak berasal dari data kandidat, dan definisinya melingkar ketika kandidat tidak memilih prioritas.
3. **R-08** — Pencocokan kampus oleh AI tanpa aturan tetap, padahal master kampus sudah ada.
4. **R-10** — "Tidak digunakan dalam penilaian" tidak menutup kebocoran lewat teks bebas dan atribut pengganti (tahun lulus, nama kampus, nama kandidat).
5. **R-17** — Tidak ada aturan versi, riwayat, dan batas untuk penilaian ulang.

Tingkat keparahan: **Kritis** = bisa menghasilkan skor yang salah atau tidak adil dan tidak terdeteksi; **Tinggi** = hasil tidak konsisten atau tidak bisa diaudit; **Sedang** = ambigu, perlu definisi; **Rendah** = kelengkapan.

## 2. Temuan pada aturan

### 2.1 Skor dan bobot (Bagian 2 dan 6)

**R-01 · Kritis · Skor akhir ditentukan model AI, bukan rumus**
- Aturan: bobot adalah pedoman; skor akhir ditentukan model AI dan boleh sedikit berbeda saat dinilai ulang.
- Masalah: tidak ada jaminan skor akhir konsisten dengan keempat subskor, dan tidak ada jaminan perubahan bobot oleh admin mengubah skor. Kandidat di sekitar ambang 50 dan 80 bisa berpindah kategori hanya karena dinilai ulang.
- Rekomendasi: ubah aturan menjadi "subskor ditentukan model AI; skor akhir = Σ(bobot × subskor), dibulatkan". Bobot menjadi mengikat dan skor bisa dijelaskan. Ini keputusan pemilik aturan (lihat PRD, K-01).

**R-02 · Tinggi · Tidak ada definisi cara subskor dihitung**
- Aturan: hanya menyebut "yang dinilai" per kriteria.
- Masalah: tidak ada rubrik per level, sehingga dua kali penilaian atau dua versi model bisa memakai standar berbeda.
- Rekomendasi: tetapkan rubrik berjenjang per subkriteria (contoh: 0 = tidak ada bukti … 3 = bukti kuat) dan beri nomor versi rubrik.

**R-03 · Sedang · Format skor tidak ditetapkan**
- Aturan: skor 0–100; kategori ≥ 80, 50–79, < 50.
- Masalah: tidak disebut bilangan bulat atau desimal, dan cara pembulatan. Skor 79,6 tidak punya kategori yang jelas.
- Rekomendasi: skor akhir bilangan bulat, pembulatan setengah ke atas, kategori dihitung setelah pembulatan.

**R-04 · Sedang · Ambang kategori tidak pernah dikalibrasi**
- Aturan: ambang 80 dan 50 berlaku untuk semua posisi.
- Masalah: tanpa kalibrasi terhadap penilaian HR, tidak diketahui apakah "Tinggi" benar-benar berarti layak. Skor dari model cenderung mengumpul di rentang tengah, sehingga filter kategori bisa tidak membedakan apa pun.
- Rekomendasi: uji sebaran skor pada data nyata sebelum peluncuran; tinjau ambang setelah 200 lamaran pertama.

**R-05 · Tinggi · Tidak ada aturan untuk data kosong**
- Aturan: tidak diatur.
- Masalah: gaji yang diharapkan, sertifikat bahasa, atau IPK bisa kosong. Tanpa aturan, model bebas memberi 0 atau nilai tengah, dan hasilnya tidak konsisten.
- Rekomendasi: subkriteria tanpa data dikeluarkan dan bobotnya dibagi ulang di dalam dimensinya; dossier diberi tanda "data tidak lengkap".

### 2.2 Kriteria (Bagian 2 dan 3)

**R-06 · Sedang · "Fresh graduate" dan "posisi junior" tidak didefinisikan**
- Aturan: fresh graduate pada posisi junior dinilai dari potensi dan proyek.
- Masalah: tidak jelas siapa yang termasuk (pengakuan kandidat? jumlah tahun sejak lulus?) dan lowongan mana yang junior. Juga tidak diatur fresh graduate yang melamar posisi non-junior, serta apakah magang, kerja lepas, dan organisasi dihitung pengalaman.
- Rekomendasi: tambahkan penanda "level junior" pada lowongan; fresh graduate = total pengalaman kerja purnawaktu di bawah 12 bulan (dihitung, bukan diakui sendiri).

**R-07 · Tinggi · IPK tidak berlaku untuk semua jenjang**
- Aturan: pendidikan minimum bisa SMA/SMK, dengan IPK minimum.
- Masalah: lulusan SMA/SMK tidak punya IPK. Skala IPK luar negeri dan skala selain 4,00 juga tidak diatur. Daftar jenjang tidak memuat D4 dan S3. Bila kandidat punya beberapa riwayat pendidikan, tidak disebut mana yang dinilai.
- Rekomendasi: IPK tidak dinilai untuk SMA/SMK (bobot dibagi ulang); formulir menyimpan skala IPK; yang dinilai adalah jenjang tertinggi yang relevan.

**R-08 · Kritis · Pencocokan kampus diserahkan ke AI tanpa aturan tetap**
- Aturan: tidak ada aturan pencocokan nama atau singkatan; master kampus hanya untuk saran isian.
- Masalah: singkatan kampus sering ambigu (UI dan UII, UNS dan UNNES, UB untuk lebih dari satu kampus). Salah cocok langsung mengubah subskor pendidikan, dan tidak bisa ditelusuri.
- Rekomendasi: formulir menyimpan ID kampus dari master; daftar tier juga menyimpan ID; pencocokan menjadi perbandingan ID. Model AI hanya dipakai untuk isian teks bebas yang tidak ada di master, dengan ambang keyakinan dan tanda untuk ditinjau HR.

**R-09 · Tinggi · Tier kampus berisiko menjadi diskriminasi tidak langsung**
- Aturan: Tier 1 mendapat nilai tertinggi; kampus di luar daftar mendapat "nilai dasar".
- Masalah: besar pengaruh tier tidak ditetapkan, "nilai dasar" tidak berangka, dan tier berkorelasi dengan daerah asal dan kemampuan ekonomi. Nama kampus juga dapat menunjukkan afiliasi agama.
- Rekomendasi: batasi porsi tier (misalnya paling besar 20% dari subskor pendidikan, setara 3 poin skor akhir pada bobot default); tetapkan angka tiap tier; pantau selisih skor antar kelompok.

**R-10 · Kritis · Larangan data demografis belum menutup jalur kebocoran**
- Aturan: usia, jenis kelamin, agama, kontak, dan media sosial tidak digunakan.
- Masalah: (a) nama kandidat, foto, status pernikahan, dan alamat tidak disebut; (b) tahun lulus dan tanggal kerja adalah pengganti usia; (c) teks bebas seperti uraian pekerjaan dan organisasi bisa memuat agama, usia, atau jenis kelamin; (d) tidak dinyatakan apakah data "tidak dikirim ke model" atau hanya "diminta diabaikan".
- Rekomendasi: gunakan daftar izin (hanya kolom tertentu yang dikirim ke model), kirim durasi bukan tanggal, pindai teks bebas sebelum dikirim, dan nyatakan secara eksplisit bahwa data terlarang tidak pernah meninggalkan sistem.

**R-11 · Tinggi · Persyaratan teks bebas dari HR bisa memasukkan kembali bias**
- Aturan: kualifikasi dan kompetensi kunci diisi HR.
- Masalah: HR dapat menulis "pria, maksimal 27 tahun" di kolom kualifikasi, dan model akan menilainya.
- Rekomendasi: periksa teks persyaratan saat lowongan disimpan; tolak atau beri peringatan bila menyebut usia, jenis kelamin, agama, status pernikahan, atau penampilan.

**R-12 · Sedang · Preferensi dan kondisi kerja belum punya arah penilaian**
- Aturan: menilai kesesuaian gaji, domisili, dan kesiapan ditempatkan.
- Masalah: tidak jelas apakah gaji di bawah rentang dinilai lebih baik (mendorong kandidat menurunkan permintaan), bagaimana domisili dinilai bila kandidat bersedia pindah, dan bagaimana posisi remote diperlakukan.
- Rekomendasi: gaji di dalam atau di bawah rentang = nilai penuh, di atas rentang turun bertahap; domisili tidak mengurangi nilai bila kandidat bersedia ditempatkan; posisi remote mengabaikan domisili.

### 2.3 Lowongan program / multi-posisi (Bagian 7)

**R-13 · Kritis · Fallback 85% dari skor utama**
- Aturan: opsi yang tidak dinilai model diberi 85% dari skor utama.
- Masalah: angka itu tidak berhubungan dengan kecocokan kandidat pada posisi tersebut, tetapi tampil seperti skor asli. Definisinya juga melingkar: bila kandidat tidak memilih prioritas, "skor utama" ditentukan dari skor tertinggi, sementara skor yang hilang justru bergantung pada skor utama. Bila opsi yang gagal adalah prioritas pertama, aturan tidak memberi jawaban.
- Rekomendasi: ulangi penilaian terlebih dahulu; bila tetap gagal tampilkan "Belum dinilai". Jika fallback tetap dipertahankan, beri tanda "estimasi", jangan ikutkan dalam penentuan prioritas otomatis, dan jangan pernah dipakai untuk prioritas pertama.

**R-14 · Tinggi · Multi-posisi dinilai tanpa bobot dan tanpa dua kriteria**
- Aturan: memakai ringkasan persyaratan (pendidikan, IPK, kompetensi, kualifikasi, jurusan), tanpa bobot.
- Masalah: pengalaman kerja dan preferensi hilang dari penilaian, sehingga skor program tidak sebanding dengan skor lowongan reguler, dan cara menyusun skor tidak didefinisikan sama sekali.
- Rekomendasi: pakai mesin yang sama untuk setiap opsi posisi; dimensi yang tidak punya persyaratan dikeluarkan dan bobot dibagi ulang.

**R-15 · Sedang · Prioritas otomatis belum lengkap**
- Aturan: tanpa pilihan kandidat, dua skor tertinggi menjadi prioritas 1 dan 2.
- Masalah: tidak ada aturan seri, jumlah maksimum pilihan, dan apakah kandidat diberi tahu penetapan itu.
- Rekomendasi: seri diputus oleh urutan opsi di konfigurasi program; penetapan otomatis ditandai di dossier.

### 2.4 Alur dan tata kelola (Bagian 1, 5, 6)

**R-16 · Tinggi · Urut dan filter skor dapat menjadi syarat gugur terselubung**
- Aturan: tidak ada penolakan otomatis; HR dapat memfilter berdasarkan skor.
- Masalah: bila HR hanya membuka kategori "Tinggi", kandidat lain tidak pernah dilihat manusia. Secara praktik itu penolakan oleh sistem.
- Rekomendasi: catat kandidat yang belum pernah dibuka; penolakan wajib dilakukan per kandidat dengan alasan; laporkan persentase kandidat yang ditinjau per kategori.

**R-17 · Tinggi · Penilaian ulang tanpa aturan**
- Aturan: HR dapat meminta penilaian ulang.
- Masalah: tidak diatur siapa yang boleh, berapa kali, apakah skor lama disimpan, dan apa yang terjadi bila persyaratan diubah setelah sebagian kandidat dinilai. HR bisa menilai ulang sampai mendapat angka yang diinginkan, dan satu daftar peringkat bisa berisi skor dari persyaratan yang berbeda.
- Rekomendasi: setiap penilaian disimpan sebagai riwayat dengan versi model, versi rubrik, dan salinan persyaratan; input yang sama menghasilkan skor yang sama; skor ditandai "usang" bila persyaratan berubah.

**R-18 · Sedang · Ringkasan, kelebihan, dan kekurangan tidak dijamin berdasar data**
- Aturan: model menghasilkan ringkasan dan daftar kelebihan/kekurangan.
- Masalah: teks buatan model bisa menyebut hal yang tidak ada di formulir.
- Rekomendasi: setiap butir harus merujuk ke kolom formulir dan subkriteria yang menjadi dasarnya.

**R-19 · Sedang · Data formulir tidak diverifikasi**
- Aturan: kandidat boleh mengubah semua isian sebelum mengirim.
- Masalah: kandidat dapat menulis semua kompetensi yang diminta lowongan. Teks bebas juga dapat berisi perintah yang ditujukan ke model.
- Rekomendasi: nilai bukti pemakaian (di pengalaman atau proyek), bukan sekadar penyebutan; tandai perbedaan besar antara hasil ekstraksi CV dan isian akhir sebagai informasi untuk HR.

**R-20 · Sedang · Keadaan "Belum dinilai" tidak punya aturan**
- Aturan: hanya disebut sebagai kategori tampilan.
- Masalah: tidak ada batas waktu, pengulangan otomatis, atau penanganan bila layanan AI gagal.
- Rekomendasi: tetapkan batas waktu penilaian, pengulangan otomatis, dan notifikasi ke HR bila gagal.

**R-21 · Sedang · Ekstraksi CV belum lengkap**
- Aturan: PDF atau Word; hasil scan diisi manual.
- Masalah: tidak diatur batas ukuran, format `.doc` lama, penyimpanan file CV, dan apakah isi CV (yang memuat data pribadi) dikirim ke layanan pihak ketiga.
- Rekomendasi: tetapkan format dan ukuran yang diterima, masa simpan file, dan larang pengiriman CV mentah ke pihak ketiga tanpa persetujuan kandidat.

**R-22 · Tinggi · Kewajiban pelindungan data pribadi tidak disebut**
- Aturan: tidak diatur.
- Masalah: tidak ada pemberitahuan kepada kandidat bahwa lamaran dinilai AI, hak mengajukan keberatan, masa simpan data, dan pengiriman data ke luar negeri. UU No. 27 Tahun 2022 memuat hak keberatan atas keputusan berbasis pemrosesan otomatis (Pasal 10) dan ketentuan transfer data ke luar negeri (Pasal 56); penerapannya pada sistem ini perlu dikonfirmasi tim legal.
- Rekomendasi: tambahkan persetujuan dan pemberitahuan di formulir, jalur keberatan, dan perjanjian pemrosesan data dengan penyedia model.

**R-23 · Sedang · Tidak ada pemantauan keadilan**
- Aturan: atribut demografis tidak dipakai dalam penilaian.
- Masalah: tanpa atribut itu sistem tidak bisa membuktikan bahwa skor tidak timpang antar kelompok.
- Rekomendasi: simpan atribut demografis terpisah dan gunakan hanya untuk laporan agregat (misalnya perbandingan proporsi kategori "Tinggi" antar kelompok), tidak pernah untuk penilaian.

**R-24 · Rendah · Sertifikat bahasa**
- Aturan: TOEFL/IELTS/TOEIC termasuk dalam Keahlian & Kompetensi.
- Masalah: tidak ada tabel kesetaraan antar tes, masa berlaku sertifikat, dan perlakuan bila posisi tidak mensyaratkan bahasa asing.
- Rekomendasi: tambahkan kolom persyaratan bahasa pada lowongan dan tabel kesetaraan; bila tidak disyaratkan, bahasa tidak memengaruhi skor.

## 3. Kesenjangan kode saat ini terhadap aturan

Temuan ini tentang repo, bukan tentang aturan. Semua dijawab di PRD.

| # | Aturan | Kondisi kode | Lokasi |
| :-- | :--- | :--- | :--- |
| G-01 | Penilaian oleh model AI | Seluruh skor dihitung dengan pencocokan teks; `typesafe_sdk` diimpor tetapi tidak pernah dipanggil | `src/domain/evaluator.py:34-39` |
| G-02 | Ekstraksi mengisi formulir dari isi CV | Nilai yang tidak ditemukan diisi data karangan: IPK 3,50, kampus "Universitas Indonesia", jurusan "Teknik Informatika", pengalaman "PT Industri Rekayasa Digital" 24 bulan, gaji 10 juta, domisili Jakarta | `src/ingestion/extractor.py:127-232` |
| G-03 | Semua opsi program dinilai | Bawaan API justru memberi fallback 85% untuk semua opsi selain yang pertama | `src/api/routes.py:53` |
| G-04 | Tanpa pilihan kandidat, dua skor tertinggi jadi prioritas | Opsi pertama dalam daftar selalu menjadi prioritas utama | `src/domain/evaluator.py:599-618` |
| G-05 | HR dapat meminta penilaian ulang | Tidak ada endpoint penilaian ulang | `src/api/routes.py` |
| G-06 | HR mengubah status kandidat | Tidak ada endpoint ubah status; tahap selalu "Seleksi" | `src/api/routes.py` |
| G-07 | Admin mengatur persyaratan dan bobot per posisi | Lowongan ditanam di kode; tidak ada endpoint tulis | `src/storage/repository.py` |
| G-08 | Kategori "Belum dinilai" | Penilaian sinkron; keadaan ini tidak pernah terjadi | `src/api/routes.py:131-166` |
| G-09 | Kontak tidak dipakai menilai, tetapi tersedia untuk HR | Endpoint kontak HR terbuka tanpa autentikasi | `src/api/routes.py:278-294` |
| G-10 | Usia tidak digunakan | `graduation_year` ikut dalam data yang dinilai | `src/domain/schemas.py:100` |
| G-11 | Data lamaran tersimpan | Penyimpanan di memori; hilang saat layanan dimulai ulang | `src/storage/repository.py` |

G-02 perlu diperbaiki lebih dulu dari yang lain: kandidat yang tidak teliti akan mengirim data yang bukan miliknya, dan data itu yang dinilai.

## 4. Yang tidak diperiksa

- Dokumentasi resmi TypeSafe (`docs.typesafe.ai`) tidak dapat diakses dari sesi ini. Kemampuan model Jev disimpulkan dari isi paket `typesafe-sdk` 0.7.5.
- Tidak ada panggilan ke model Jev yang dijalankan (kunci API tidak tersedia), sehingga kestabilan skor dan mutu pada teks bahasa Indonesia belum terbukti.
- Rangkaian uji repo tidak dijalankan.
- Aturan versi lengkap (bukan "versi ringkas") tidak tersedia; sebagian temuan mungkin sudah dijawab di sana.
