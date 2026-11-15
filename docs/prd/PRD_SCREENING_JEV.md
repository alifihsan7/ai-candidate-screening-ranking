# PRD — Screening & Peringkat Kandidat dengan Jev (TypeSafe)

| | |
| :--- | :--- |
| Produk | AI Candidate Screening & Ranking — Web Recruitment TIG |
| Status | Draf untuk ditinjau |
| Tanggal | 15 November 2026 |
| Dasar | `Rule Screening CV - TIG 2.pdf`, `docs/audit/AUDIT_RULE_SCREENING_CV_TIG.md` (kode temuan R-xx dan G-xx dirujuk di sini) |
| Menggantikan | Bagian mesin penilaian pada `docs/spec/01_TIG_RECRUITMENT_SPEC.md` (Bab 3–5). Rumus intra-dimensi di spesifikasi itu tetap dipakai sebagai nilai awal. |

## 1. Ringkasan

Aplikasi ini membantu HR memprioritaskan pelamar. Kandidat mengisi formulir (boleh diisi otomatis dari CV), sistem memberi skor kecocokan 0–100 dengan empat subskor dan penjelasan, lalu HR memutuskan kelanjutan setiap kandidat secara manual.

Aturan TIG meminta penilaian dilakukan model AI. Kode saat ini belum memakai model apa pun (G-01). PRD ini menetapkan model yang dipakai adalah **Jev** dari TypeSafe, dan menjawab pertanyaan arsitektur: hybrid atau full Jev.

**Keputusan yang diusulkan: hybrid dengan Jev sebagai penilai utama.**

- Jev menilai semua hal yang butuh pemahaman makna: bukti penguasaan kompetensi, relevansi pengalaman, kedalaman lingkup kerja, relevansi jurusan, potensi fresh graduate.
- Kode menghitung semua hal yang berupa fakta atau kebijakan: IPK terhadap minimum, jenjang, gaji terhadap rentang, tier kampus, penjumlahan berbobot, kategori, prioritas, dan penyaringan data pribadi.
- Full Jev (subskor dan skor akhir langsung dari Jev) **bisa dibuat untuk penilaian** dan disertakan sebagai mode pembanding, tetapi tidak menjadi bawaan. Alasannya ada di Bagian 5.

Dua hal tidak bisa dikerjakan Jev dalam mode mana pun, karena Jev tidak menghasilkan teks: mengisi formulir dari CV, dan menulis ringkasan naratif. Keduanya tetap dikerjakan kode (Bagian 7.1 dan 8.3).

## 2. Masalah

1. HR menerima ratusan lamaran per lowongan dan tidak sempat membaca semuanya dengan standar yang sama.
2. Mesin penilaian sekarang mencocokkan teks secara harfiah. "Golang" cocok dengan "Go", tetapi "membangun layanan pembayaran berbasis microservice" tidak dikenali sebagai bukti kompetensi apa pun.
3. Aturan TIG menyerahkan skor akhir ke model AI tanpa rumus, sehingga hasil tidak bisa diulang dan bobot tidak mengikat (R-01).
4. Ekstraksi CV saat ini mengisi kolom kosong dengan data karangan (G-02).

## 3. Tujuan dan batasan

**Tujuan**

- T1. Skor yang selaras dengan penilaian HR berpengalaman (ukuran di Bagian 10).
- T2. Skor yang sama untuk input yang sama, dan dapat ditelusuri sampai ke subkriteria.
- T3. Bobot per posisi benar-benar menentukan skor akhir.
- T4. Data demografis dan kontak tidak pernah dikirim ke model.
- T5. Tidak ada keputusan otomatis: setiap perubahan status dilakukan HR.

**Di luar lingkup versi ini**

- Penolakan atau kelulusan otomatis, dalam bentuk apa pun.
- Membaca CV hasil scan (sesuai aturan: kandidat mengisi manual).
- Ringkasan naratif buatan model generatif (lihat K-05).
- Verifikasi keaslian ijazah, sertifikat, atau riwayat kerja.
- Penjadwalan asesmen dan interview.

## 4. Pengguna

| Peran | Kebutuhan utama |
| :--- | :--- |
| Kandidat | Melamar dengan cepat; memastikan data yang dinilai benar |
| Rekruter HR | Melihat peringkat, alasan skor, dan memindahkan kandidat antar tahap |
| Admin HR | Mengatur persyaratan, bobot, dan tier kampus per lowongan |
| Peneliti / auditor | Memeriksa konsistensi, keadilan, dan riwayat penilaian |

## 5. Hybrid atau full Jev

### 5.1 Apa yang bisa dilakukan Jev

Diperiksa dari paket `typesafe-sdk` 0.7.5. Dokumentasi resmi tidak dapat diakses saat PRD ini ditulis (lihat Bagian 13).

| Hal | Fakta |
| :--- | :--- |
| Cara pakai | Satu permintaan berisi `state` (teks, JSON, atau gambar) dan beberapa pertanyaan bernama |
| `noul` | Pertanyaan ya/tidak; jawaban berupa peluang 0–1 |
| `choice` | Memilih satu label dari daftar; jawaban berisi label, keyakinan, dan peluang tiap label |
| `score` | Menilai dengan rubrik berurutan mulai level 0; jawaban berupa nilai harapan (bisa pecahan), keyakinan, dan peluang tiap level |
| `box` | Menemukan lokasi objek dalam gambar |
| Teks bebas | **Tidak ada.** Jev tidak menulis kalimat dan tidak mengembalikan isi kolom |
| Model | Alias bawaan `jev-latest`; jawaban menyebut nama model yang sebenarnya dipakai |
| Bawaan SDK | Batas waktu 10 detik, pengulangan otomatis 2 kali, token masukan dilaporkan per permintaan |

### 5.2 Perbandingan

| | Hybrid (diusulkan) | Full Jev |
| :--- | :--- | :--- |
| Subskor | Gabungan penilaian Jev per subkriteria dan fakta yang dihitung kode | Satu pertanyaan `score` per dimensi |
| Skor akhir | Σ(bobot × subskor) | Satu pertanyaan `score` "kecocokan keseluruhan", bobot disebut di instruksi |
| Bobot admin | Mengikat, bisa diuji | Hanya pedoman; pengaruhnya tidak bisa dijamin |
| Fakta (IPK, gaji, jenjang) | Selalu tepat | Dinilai secara probabilistik, bisa meleset |
| Penjelasan | Tiap butir merujuk subkriteria dan kolom formulir | Hanya level per dimensi |
| Sesuai teks aturan sekarang | Tidak; perlu perubahan aturan (K-01) | Ya |
| Jumlah pertanyaan per kandidat | Sekitar 15–30 | 5 |

### 5.3 Rekomendasi

Pakai hybrid sebagai mesin resmi. Jalankan full Jev bersamaan sebagai mode bayangan: hasilnya disimpan tetapi tidak ditampilkan ke HR. Setelah data pembanding dari HR tersedia (Tahap 4), bandingkan keduanya. Bila full Jev lebih selaras dengan HR dengan selisih yang berarti, keputusan ini ditinjau ulang.

Yang dimaksud "hybrid" di sini bukan mempertahankan pencocokan teks yang ada sekarang. Semua pencocokan teks untuk hal semantik (`fuzzy_similarity`, rumpun jurusan, kata kunci kepemimpinan) diganti Jev.

## 6. Alur

1. Kandidat memilih lowongan dan, bila mau, mengunggah CV (PDF atau DOCX).
2. Sistem mengisi draf formulir dari CV. Kolom yang tidak ditemukan dibiarkan kosong.
3. Kandidat meninjau, melengkapi, dan mengirim formulir.
4. Sistem memisahkan data pribadi, menyimpan lamaran, dan menandainya "Belum dinilai".
5. Mesin penilaian berjalan di latar: menghitung fakta, memanggil Jev, menyusun skor dan penjelasan.
6. HR melihat daftar kandidat, mengurutkan dan memfilter, membuka dossier, lalu mengubah status secara manual: Seleksi → Asesmen → Interview → SPK, atau Ditolak.

## 7. Kebutuhan fungsional

Prioritas: **P0** wajib untuk rilis pertama, **P1** segera setelahnya, **P2** nanti.

### 7.1 Formulir dan ekstraksi CV

| ID | Kebutuhan | Prioritas |
| :-- | :--- | :-- |
| F-01 | Menerima PDF dan DOCX. File yang tidak menghasilkan teks (hasil scan) ditolak dengan pesan agar kandidat mengisi manual. | P0 |
| F-02 | Kolom yang tidak ditemukan di CV dikosongkan. Tidak ada nilai bawaan untuk IPK, kampus, jurusan, pengalaman, gaji, atau domisili (memperbaiki G-02). | P0 |
| F-03 | Kolom kampus memakai pencarian dari master kampus dan menyimpan ID kampus. Teks bebas diizinkan bila kampus tidak ada di master. | P0 |
| F-04 | Formulir menampilkan pemberitahuan bahwa lamaran dinilai dengan bantuan AI dan meminta persetujuan (R-22). | P0 |
| F-05 | Kolom yang diisi otomatis diberi tanda supaya kandidat tahu mana yang perlu diperiksa. | P1 |
| F-06 | Jev mengelompokkan potongan teks CV ke bagian (pendidikan, pengalaman, keahlian, lainnya) dengan `choice` untuk meningkatkan ketepatan pengisian. Nilai kolom tetap diambil oleh kode. | P2 |

### 7.2 Pemisahan data pribadi

| ID | Kebutuhan | Prioritas |
| :-- | :--- | :-- |
| P-01 | Data yang dikirim ke Jev disusun dari daftar izin: pendidikan (jenjang, jurusan, IPK), pengalaman (perusahaan, jabatan, durasi bulan, uraian), proyek, keahlian, bahasa, preferensi. Kolom lain tidak ikut. | P0 |
| P-02 | Nama, tanggal lahir, jenis kelamin, agama, status pernikahan, foto, kontak, alamat lengkap, media sosial, tahun lulus, dan tanggal mulai/selesai kerja tidak pernah dikirim (R-10, G-10). | P0 |
| P-03 | Nama kampus tidak dikirim; tier kampus dihitung kode. Satu-satunya pengecualian adalah kampus isian teks bebas (Bagian 8.1). | P0 |
| P-04 | Teks bebas dibersihkan dari email, nomor telepon, tautan, dan NIK sebelum dikirim. | P0 |
| P-05 | Teks bebas diperiksa dengan `noul`: "apakah teks ini menyebut usia, jenis kelamin, agama, atau status pernikahan?" Bila peluang tinggi, kalimat itu dibuang dari data penilaian dan dicatat. | P1 |
| P-06 | Uji otomatis mencegat permintaan keluar dan gagal bila ada kolom terlarang. | P0 |

### 7.3 Mesin penilaian

| ID | Kebutuhan | Prioritas |
| :-- | :--- | :-- |
| S-01 | Menghasilkan skor akhir bilangan bulat 0–100, empat subskor, ringkasan, kelebihan, dan kekurangan. | P0 |
| S-02 | Skor akhir = Σ(bobot × subskor), dibulatkan setengah ke atas. Bobot diambil dari lowongan dan totalnya wajib 100%. | P0 |
| S-03 | Kategori dihitung dari skor akhir: Tinggi ≥ 80, Sedang 50–79, Rendah < 50, Belum dinilai bila skor belum ada. Kategori hanya untuk tampilan. | P0 |
| S-04 | Subkriteria tanpa data dikeluarkan dan bobotnya dibagi ulang dalam dimensinya; dossier diberi tanda "data tidak lengkap" (R-05). | P0 |
| S-05 | Setiap penilaian disimpan sebagai satu catatan: waktu, nama model dari jawaban Jev, versi rubrik, salinan persyaratan, sidik data masukan, seluruh jawaban Jev, dan hasil hitung. | P0 |
| S-06 | Input, persyaratan, model, dan rubrik yang sama mengembalikan hasil tersimpan; Jev tidak dipanggil lagi. | P0 |
| S-07 | Keyakinan Jev yang rendah pada subkriteria berbobot besar memberi tanda "perlu ditinjau" pada dossier. Tanda ini tidak mengubah skor. | P1 |
| S-08 | Bila Jev gagal setelah pengulangan, lamaran tetap "Belum dinilai", dijadwalkan ulang, dan HR diberi tahu bila tetap gagal. Sistem tidak beralih diam-diam ke mesin lama. | P0 |
| S-09 | Teks kandidat hanya ditempatkan di `state`; instruksi dan rubrik hanya berasal dari kode dan konfigurasi lowongan. | P0 |
| S-10 | Mode full Jev berjalan sebagai bayangan dan hasilnya disimpan di catatan penilaian yang sama. | P1 |

### 7.4 Lowongan program / multi-posisi

| ID | Kebutuhan | Prioritas |
| :-- | :--- | :-- |
| M-01 | Kandidat dinilai terhadap semua opsi posisi dengan mesin yang sama, secara paralel (memperbaiki G-03). | P0 |
| M-02 | Bila kandidat memilih prioritas, skor utama = skor prioritas pertama. Opsi lain tetap mendapat skor dan alasan singkat. | P0 |
| M-03 | Bila kandidat tidak memilih, dua opsi dengan skor tertinggi menjadi prioritas 1 dan 2. Seri diputus oleh urutan opsi di konfigurasi program. Penetapan otomatis ditandai (memperbaiki G-04). | P0 |
| M-04 | Tier kampus tidak dipakai pada lowongan program. | P0 |
| M-05 | Opsi yang gagal dinilai: perlakuan mengikuti keputusan K-02. | P0 |

### 7.5 Layar HR

| ID | Kebutuhan | Prioritas |
| :-- | :--- | :-- |
| H-01 | Daftar kandidat per lowongan dengan urut dan filter berdasarkan skor dan kategori. | P0 |
| H-02 | Dossier menampilkan skor, subskor, penjelasan, tanda (data tidak lengkap, perlu ditinjau, estimasi, usang), dan rincian subkriteria. | P0 |
| H-03 | HR mengubah status kandidat secara manual. Penolakan dilakukan per kandidat dan wajib menyertakan alasan (R-16). | P0 |
| H-04 | HR dapat meminta penilaian ulang. Hasil lama tetap tersimpan dan terlihat di riwayat (R-17). | P0 |
| H-05 | Skor ditandai "usang" bila persyaratan atau bobot lowongan berubah setelah penilaian. Tersedia tombol nilai ulang untuk semua kandidat lowongan itu. | P1 |
| H-06 | Kontak kandidat hanya dapat dibuka pengguna yang masuk dengan peran HR; setiap pembukaan dicatat (memperbaiki G-09). | P0 |
| H-07 | Laporan per lowongan: jumlah kandidat per kategori dan berapa yang sudah dibuka HR. | P1 |

### 7.6 Admin lowongan

| ID | Kebutuhan | Prioritas |
| :-- | :--- | :-- |
| A-01 | Membuat dan mengubah lowongan: pendidikan minimum, IPK minimum, jurusan, pengalaman, kompetensi kunci, kualifikasi, lokasi, model kerja, rentang gaji, bobot (memperbaiki G-07). | P0 |
| A-02 | Bobot empat kriteria ditolak bila totalnya bukan 100%. | P0 |
| A-03 | Daftar Tier 1–3 dipilih dari master kampus dan disimpan sebagai ID. | P0 |
| A-04 | Penanda "level junior" dan kolom persyaratan bahasa (jenis tes dan skor minimum) pada lowongan (R-06, R-24). | P0 |
| A-05 | Teks kualifikasi diperiksa dengan `noul` saat disimpan; admin diperingatkan bila menyebut usia, jenis kelamin, agama, status pernikahan, atau penampilan (R-11). | P1 |
| A-06 | Program multi-posisi: daftar opsi posisi berurutan, masing-masing dengan persyaratannya. | P0 |

## 8. Rancangan penilaian hybrid

### 8.1 Sumber nilai per subkriteria

Porsi di dalam dimensi adalah nilai awal dan akan dikalibrasi pada Tahap 4. Sebagian besar diambil dari spesifikasi yang ada; pemisahan kompetensi dan kualifikasi (50% dan 30%) adalah usulan baru.

| Dimensi | Subkriteria | Porsi | Sumber | Cara |
| :--- | :--- | :-: | :--- | :--- |
| Keahlian & Kompetensi | Kompetensi kunci | 50% | Jev | `score` 4 level per kompetensi: tidak disebut / hanya disebut / dipakai di pengalaman atau proyek / keahlian utama dengan hasil |
| | Kualifikasi | 30% | Jev | `score` 4 level per kualifikasi, rubrik yang sama |
| | Bahasa | 20% | Kode | Skor sertifikat terhadap minimum lowongan; dikeluarkan bila lowongan tidak mensyaratkan |
| Pengalaman Kerja | Durasi relevan | 40% | Jev + kode | Jev memberi relevansi tiap pengalaman (`score` 4 level); kode menjumlahkan bulan × relevansi dan membandingkan dengan syarat |
| | Relevansi bidang | 35% | Jev | `score` 4 level untuk keseluruhan riwayat terhadap posisi |
| | Lingkup dan kedalaman | 25% | Jev | `score` 5 level: tugas pelaksana … memimpin lingkup besar dengan hasil terukur |
| Pengalaman (fresh graduate, posisi junior) | Proyek relevan | 45% | Jev | `score` per proyek terhadap kompetensi posisi |
| | Potensi | 35% | Jev | `score` dari proyek, magang, dan prestasi |
| | Organisasi | 20% | Jev | `score` peran dan tanggung jawab |
| Pendidikan & IPK | Jenjang | 25% | Kode | Perbandingan dengan jenjang minimum |
| | IPK | 30% | Kode | Perbandingan dengan IPK minimum; dikeluarkan untuk SMA/SMK |
| | Relevansi jurusan | 25% | Jev | `choice`: sama / serumpun / terkait / tidak terkait |
| | Tier kampus | 20% | Kode | Perbandingan ID; 0% bila daftar tier kosong atau lowongan program |
| Preferensi & Kondisi Kerja | Gaji | 40% | Kode | Penuh bila di dalam atau di bawah rentang; turun bertahap di atas rentang |
| | Domisili | 35% | Kode | Tabel kota dan wilayah komuter; penuh untuk posisi remote |
| | Kesiapan ditempatkan | 25% | Kode | Jawaban ya/tidak di formulir |

Jalur fresh graduate dipilih oleh kode: total pengalaman purnawaktu di bawah 12 bulan **dan** lowongan berlevel junior.

Kampus yang diisi dengan teks bebas (tidak ada di master) dicocokkan Jev dengan `choice` terhadap nama-nama di daftar tier plus pilihan "tidak ada yang cocok". Hasil dengan keyakinan rendah dianggap di luar daftar dan diberi tanda untuk ditinjau HR. Hanya pada kasus ini nama kampus dikirim ke Jev.

### 8.2 Bentuk permintaan

Satu permintaan per pasangan kandidat–posisi. Nilai `score` dinormalkan menjadi 0–100 dengan membaginya dengan level tertinggi.

```python
from typesafe_sdk import AsyncTypeSafeClient, Choice, Score

BUKTI = [
    "Tidak disebut sama sekali di formulir.",
    "Hanya disebut di daftar keahlian, tanpa bukti pemakaian.",
    "Dipakai dalam setidaknya satu pengalaman kerja atau proyek.",
    "Menjadi keahlian utama di beberapa pengalaman, dengan hasil yang diuraikan.",
]

pertanyaan = {
    f"kompetensi_{i}": Score(instructions=f"Seberapa kuat bukti kandidat menguasai: {k}?", criteria=BUKTI)
    for i, k in enumerate(posisi.key_competencies)
}
pertanyaan["jurusan"] = Choice(
    instructions=f"Hubungan jurusan kandidat dengan jurusan yang direkomendasikan: {posisi.recommended_majors}",
    criteria={"sama": None, "serumpun": None, "terkait": None, "tidak_terkait": None},
)

hasil = await klien.system_one(state=data_bersih, questions=pertanyaan, model=MODEL_JEV)
level = hasil.scores["kompetensi_0"].score          # 0,0–3,0
yakin = hasil.scores["kompetensi_0"].confidence     # 0–1
```

### 8.3 Penjelasan tanpa model generatif

Jev tidak menulis teks, jadi penjelasan disusun dari hasil penilaian:

- **Kelebihan**: tiga subkriteria dengan sumbangan terbesar ke skor akhir. Contoh: "PostgreSQL — keahlian utama dengan hasil yang diuraikan"; "IPK 3,62, di atas minimum 3,00".
- **Kekurangan**: tiga subkriteria dengan kehilangan poin terbesar. Contoh: "Docker — tidak disebut di formulir"; "Gaji yang diharapkan 12% di atas rentang".
- **Ringkasan**: satu kalimat berisi kategori, jalur penilaian (berpengalaman atau fresh graduate), kelebihan teratas, dan kekurangan teratas.

Setiap butir menyimpan rujukan ke subkriteria asalnya, sehingga tidak ada pernyataan yang tidak berdasar data (R-18).

### 8.4 Mode full Jev (bayangan)

Lima pertanyaan `score` dalam satu permintaan: satu per dimensi dengan rubrik 5 level, dan satu "kecocokan keseluruhan" yang menyebut bobot di instruksinya. Data masukan sama dengan mode hybrid ditambah persyaratan lowongan. Hasil disimpan untuk dibandingkan dan tidak ditampilkan ke HR.

## 9. Kebutuhan non-fungsional

| ID | Kebutuhan |
| :-- | :--- |
| N-01 | Penyimpanan permanen di basis data untuk lamaran, lowongan, catatan penilaian, dan riwayat status (memperbaiki G-11). |
| N-02 | Autentikasi dan peran: kandidat, rekruter, admin, auditor. |
| N-03 | Penilaian berjalan di latar; pengiriman formulir tidak menunggu Jev. |
| N-04 | Nama model Jev ditetapkan lewat konfigurasi, bukan alias yang bisa berubah. Pergantian model atau rubrik menaikkan versi dan menandai skor lama sebagai usang. |
| N-05 | Kunci API disimpan sebagai rahasia lingkungan (`TYPESAFE_API_KEY`), tidak di repo. |
| N-06 | Log tidak memuat isi formulir. SDK tidak menyamarkan isi permintaan di log, jadi level log produksi tidak boleh `debug`. |
| N-07 | Data demografis disimpan terpisah, hanya dipakai untuk laporan keadilan agregat (R-23). |
| N-08 | Masa simpan data kandidat dan file CV ditetapkan dan dijalankan otomatis (R-21, R-22). |

## 10. Ukuran keberhasilan

Angka berikut adalah usulan dan perlu disetujui HR.

| Ukuran | Target | Cara ukur |
| :--- | :--- | :--- |
| Selaras dengan HR | Korelasi peringkat (Spearman) ≥ 0,70 | Minimal 150 lamaran dari 3 posisi, dinilai 3 rekruter; dibandingkan dengan median mereka |
| Bobot mengikat | 100% | Uji otomatis: skor akhir selalu sama dengan rumus |
| Kestabilan | Selisih ≤ 2 poin pada ≥ 95% lamaran | 20 kali penilaian paksa pada data yang sama |
| Cakupan | ≥ 99% lamaran ternilai dalam 60 detik | Catatan penilaian |
| Gagal dinilai | < 1% | Catatan penilaian |
| Kebocoran data pribadi | 0 | Uji P-06 |
| Keadilan | Rasio proporsi kategori "Tinggi" antar kelompok ≥ 0,80 | Laporan bulanan dari N-07; di bawah target memicu pemeriksaan |
| Tinjauan manusia | Dilaporkan, tanpa target awal | Persentase kandidat yang dibuka HR per kategori |

## 11. Tahapan

| Tahap | Isi | Selesai bila |
| :--- | :--- | :--- |
| 0. Keputusan dan data | Keputusan K-01 sampai K-06; kunci API dan akses dokumentasi TypeSafe; HR menilai data pembanding; perbaikan G-02 | Semua keputusan tercatat; data pembanding tersedia |
| 1. Mesin hybrid (bayangan) | Klien Jev, penyusun data bersih, rubrik versi 1, catatan penilaian, mode full Jev; mesin lama masih yang tampil | Uji P-06 lulus; skor hybrid tersimpan untuk semua lamaran uji |
| 2. HR dan admin | Basis data, peran, kelola lowongan, tier berbasis ID, ubah status, nilai ulang, riwayat, "Belum dinilai" | Seluruh P0 di 7.5 dan 7.6 berfungsi |
| 3. Multi-posisi | Penilaian semua opsi, prioritas otomatis, perlakuan gagal nilai | Seluruh P0 di 7.4 berfungsi |
| 4. Kalibrasi dan uji coba | Bandingkan hybrid, full Jev, dan mesin lama terhadap HR; atur porsi intra-dimensi; laporan keadilan pertama | Target Bagian 10 tercapai; mesin lama dihapus |

## 12. Risiko

| Risiko | Dampak | Penanganan |
| :--- | :--- | :--- |
| Mutu Jev pada teks bahasa Indonesia belum terbukti | Skor tidak selaras dengan HR | Uji pada data pembanding di Tahap 1 sebelum membangun layar HR |
| Batas Jev (jumlah pertanyaan, ukuran masukan) belum diketahui | Rancangan satu permintaan per posisi tidak muat | Pecah per dimensi; rancangan tidak bergantung pada satu permintaan |
| Layanan Jev lambat atau mati | Lamaran menumpuk di "Belum dinilai" | S-08; pemantauan antrean |
| Data kandidat diproses pihak ketiga di luar negeri | Kepatuhan UU PDP | K-06 menjadi syarat rilis produksi |
| Kandidat menulis semua kompetensi tanpa bukti | Skor naik tanpa dasar | Rubrik menilai bukti pemakaian, bukan penyebutan |
| HR hanya melihat kategori "Tinggi" | Penolakan terselubung | H-03, H-07 |
| Model Jev berganti versi | Skor lama dan baru tidak sebanding | N-04 |

## 13. Keputusan dan pertanyaan terbuka

**Keputusan yang dibutuhkan dari pemilik aturan**

| ID | Keputusan | Usulan |
| :-- | :--- | :--- |
| K-01 | Skor akhir dihitung rumus (hybrid) atau ditentukan model (full Jev)? Hybrid mengharuskan teks aturan Bagian 2 diubah. | Rumus |
| K-02 | Opsi posisi yang gagal dinilai: tetap 85% dari skor utama, atau "Belum dinilai"? | "Belum dinilai" dengan pengulangan otomatis. Bila 85% dipertahankan: diberi tanda "estimasi", tidak ikut penentuan prioritas otomatis, dan tidak berlaku untuk prioritas pertama |
| K-03 | Pencocokan kampus memakai ID master, bukan model AI? | Ya |
| K-04 | Lowongan program memakai mesin empat dimensi yang sama? | Ya; dimensi tanpa persyaratan dikeluarkan |
| K-05 | Penjelasan cukup disusun dari hasil penilaian, atau perlu narasi dari model generatif lain? | Disusun dari hasil penilaian |
| K-06 | Apakah data kandidat boleh dikirim ke TypeSafe, dan dengan perjanjian apa? | Perlu tinjauan legal sebelum produksi |

**Pertanyaan untuk TypeSafe** (tidak terjawab dari paket SDK)

1. Batas jumlah pertanyaan, jumlah level rubrik, dan ukuran masukan per permintaan.
2. Apakah jawaban untuk masukan yang sama selalu identik.
3. Mutu pada teks bahasa Indonesia dan campuran Indonesia–Inggris.
4. Nama model tetap yang bisa dipakai menggantikan `jev-latest`, dan kebijakan penghentian model.
5. Harga, batas laju permintaan, dan jaminan ketersediaan.
6. Lokasi pemrosesan, masa simpan data, dan apakah data dipakai untuk melatih model.

`docs.typesafe.ai` perlu diizinkan di pengaturan jaringan lingkungan ini agar pertanyaan 1–4 bisa diperiksa langsung.
