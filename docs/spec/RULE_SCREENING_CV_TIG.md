# Aturan Screening CV & Penilaian Kandidat — Web Recruitment TIG

*Versi ringkas untuk peneliti*

> Salinan teks dari `Rule Screening CV - TIG.pdf` (dokumen asli, berlaku). Isinya tidak diubah; hanya dipindah ke Markdown supaya mudah dicari dan dirujuk. Bila ada selisih, PDF yang benar.

## 1. Alur Singkat

1. **Unggah CV (opsional).** Kandidat mengunggah CV dalam format PDF atau Word.
2. **Ekstraksi data.** Sistem membaca isi CV dan mengisi formulir lamaran secara otomatis (data diri, pendidikan, pengalaman kerja, keahlian, kemampuan bahasa). CV berupa hasil scan/gambar tidak dapat dibaca, sehingga kandidat mengisi formulir secara manual.
3. **Kandidat meninjau.** Kandidat memeriksa dan dapat mengubah isian formulir sebelum mengirim lamaran.
4. **Penilaian AI.** Setelah lamaran dikirim, model AI menilai kecocokan kandidat dengan lowongan menggunakan **data formulir lamaran** (bukan file CV aslinya) dan persyaratan lowongan. Hasilnya berupa **skor 0–100**, **4 sub-skor**, ringkasan, kelebihan, dan kekurangan.
5. **Keputusan HR.** HR melihat skor dan penjelasannya, lalu dapat mengurutkan atau memfilter kandidat berdasarkan skor. HR juga dapat meminta penilaian ulang. Status kandidat diubah **secara manual oleh HR**.

## 2. Kriteria dan Bobot Default

| Kriteria | Bobot default | Yang dinilai |
| :--- | :--- | :--- |
| Keahlian & Kompetensi | **40%** | Kesesuaian keahlian dan kemampuan bahasa (termasuk sertifikat seperti TOEFL/IELTS/TOEIC) dengan kualifikasi dan kompetensi kunci posisi |
| Pengalaman Kerja | **35%** | Relevansi bidang, lingkup, durasi, dan kedalaman pengalaman. Untuk fresh graduate pada posisi junior, yang dinilai adalah potensi dan proyek yang relevan |
| Pendidikan & IPK | **15%** | Jenjang dan IPK dibandingkan dengan syarat minimum, relevansi jurusan, serta tier kampus |
| Preferensi & Kondisi Kerja | **10%** | Kesesuaian gaji yang diharapkan, domisili terhadap lokasi dan model kerja (WFO/Hybrid/Remote), serta kesiapan ditempatkan |

- Bobot **dapat diatur per posisi** oleh admin, dan totalnya **wajib 100%**.
- Bobot dipakai sebagai pedoman bagi model AI. Skor akhir ditentukan oleh model AI, bukan dihitung dengan rumus tetap, sehingga hasilnya dapat sedikit berbeda jika dinilai ulang.

## 3. Persyaratan yang Diatur per Posisi

Pendidikan minimum (SMA/SMK, D3, S1, S2, atau semua jenjang), IPK minimum, jurusan yang direkomendasikan, daftar kampus per tier (Tier 1–3), pengalaman yang dibutuhkan, kualifikasi dan kompetensi kunci, lokasi dan model kerja, rentang gaji, serta bobot keempat kriteria.

Semua persyaratan ini menjadi **bahan pertimbangan penilaian, bukan syarat gugur**.

## 4. Nama Kampus dan Tier Kampus

- Nama kampus kandidat diambil dari riwayat pendidikan di data pelamar.
- Kampus hanya ikut dinilai pada **lowongan reguler** dan hanya jika HR mengisi daftar **Tier 1–3** untuk lowongan tersebut (menu Lowongan > Target Pendidikan).
- Model AI mencocokkan kampus kandidat dengan daftar tier: **Tier 1** mendapat nilai tertinggi untuk komponen kampus, disusul **Tier 2**, lalu **Tier 3**. Kampus di luar daftar mendapat nilai dasar, tetapi kandidat tetap dinilai adil berdasarkan jenjang dan IPK.
- Jika daftar tier kosong, nama kampus tidak berpengaruh pada skor.
- Tidak ada aturan tetap untuk mencocokkan nama atau singkatan kampus (misalnya "UI" dengan "Universitas Indonesia"). Pencocokan dilakukan oleh model AI.
- Sistem memiliki master daftar kampus beserta singkatannya. Daftar ini tidak memuat tier dan hanya dipakai untuk saran isian formulir.
- Lowongan program/gabungan tidak menggunakan tier kampus.

## 5. Data yang Tidak Digunakan dalam Penilaian

**Usia/tanggal lahir, jenis kelamin, dan agama** tidak digunakan dalam penilaian. Kontak (email/HP) dan tautan media sosial juga tidak digunakan.

## 6. Kategori Skor (hanya untuk tampilan)

| Kategori | Rentang skor |
| :--- | :--- |
| Tinggi | ≥ 80 |
| Sedang | 50 – 79 |
| Rendah | < 50 |
| Belum dinilai | skor belum tersedia |

Kategori ini hanya digunakan untuk warna dan filter di layar HR. **Tidak ada penolakan otomatis, syarat gugur (knockout), atau nilai kelulusan minimum.** Semua kandidat masuk ke tahap awal, dan HR yang memutuskan kelanjutannya (Seleksi → Asesmen → Interview → SPK, atau Ditolak).

## 7. Lowongan Program / Gabungan (Multi-Posisi)

- Kandidat dinilai terhadap **semua opsi posisi** dalam program tersebut sekaligus.
- Jika kandidat memilih urutan prioritas, skor utamanya adalah skor untuk **pilihan prioritas pertama**. Opsi lain tetap mendapat skor dan alasan singkat.
- Jika kandidat tidak memilih posisi, sistem otomatis menetapkan **2 posisi dengan skor tertinggi** sebagai prioritas 1 dan 2.
- Jika suatu opsi posisi tidak mendapat penilaian dari model AI, skornya ditetapkan **85% dari skor utama** (dibulatkan).
- Penilaian multi-posisi menggunakan ringkasan persyaratan setiap posisi (pendidikan, IPK, kompetensi kunci, kualifikasi, dan jurusan), tanpa bobot kriteria.
