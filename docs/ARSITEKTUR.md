# Logika Sistem

## Tujuan

Membantu Recruiter TIG menyaring dan meranking pelamar dengan cepat, memakai aturan penilaian yang sama untuk semua kandidat.

## Siapa yang memakai

- **Pelamar** membuat akun, mengunggah CV, mengecek formulir, lalu mengirim lamaran. Pelamar hanya melihat posisi dan tahap lamaran, tanpa skor.
- **Recruiter** membuat dan mengelola lowongan, melihat ranking kandidat, dan membuka Detail Kandidat beserta alasan penilaiannya.

## Pembagian peran

| Pihak | Tugas | Tidak boleh |
| :--- | :--- | :--- |
| Docling | Membaca file CV menjadi teks | |
| Gemini (cadangan: pembaca tanpa AI) | Menyusun isian formulir dari teks CV | Mengarang data |
| Jev | Memberi semua angka penilaian | |
| Gemini | Menulis ringkasan, kelebihan, dan kekurangan | Menghitung atau mengubah skor |
| Recruiter | Memutuskan, berdasarkan ranking dan penjelasan | |

## Alur

1. **Lowongan dibuat.** Recruiter mengisi bobot penilaian (total wajib 100%), tier kampus, dan opsi program kalau ada.
2. **Pelamar mengunggah CV.** Sistem membaca teksnya (lihat "Pembaca CV"), lalu membuang nama, kontak, alamat, dan usia sebelum diproses lebih lanjut. Berkas CV-nya sendiri disimpan terenkripsi di database dan ditautkan ke lamaran saat formulir dikirim.
3. **Isian formulir disusun.** Pendidikan, pengalaman, proyek, dan keahlian diambil dari CV. Setiap nilai harus ada di teks CV. Kalau tidak ditemukan, kolomnya dibiarkan kosong. Kalau Gemini gagal, pembaca cadangan tanpa AI mengambil alih.
4. **Pelamar mengecek dan mengirim.** Pelamar melengkapi formulir yang kosong, menyetujui pemakaian data, lalu mengirim.
5. **Kandidat dinilai.** Data yang diizinkan dikirim ke Jev (lihat "Cara Jev menilai").
6. **Penjelasan ditulis.** Gemini menulis ringkasan dari temuan Jev. Hasilnya dicek: tanpa kontak, dan setiap angka harus ada di data. Kalau tidak lolos cek, dipakai kalimat standar.
7. **Ranking tampil.** Kandidat diurutkan per lowongan menurut skor akhir. Recruiter membuka Detail Kandidat untuk melihat ringkasan dan jejak penalaran per kriteria. Dari sini Recruiter bisa memindahkan kandidat antar tahap.

## Pembaca CV

Membaca CV dilakukan dua tahap. Tahap 1 berjalan di server sendiri, tahap 2 memakai Gemini.

1. **Docling membaca file jadi teks.**
   - PDF: Docling memisahkan kolom dan bagian CV, jadi CV berdesain (Canva, dua kolom) tetap terbaca urut dengan judul bagiannya.
   - CV hasil scan atau gambar: Docling menjalankan OCR lewat Tesseract (bahasa Inggris dan Indonesia).
   - Word (DOCX) dan teks biasa dibaca langsung.
   - Kalau Docling tidak tersedia atau gagal, PDF dibaca dengan PyMuPDF (plus Tesseract untuk halaman gambar).
2. **Gemini menyusun isian** (pendidikan, pengalaman, proyek, keahlian) dari teks itu. Kalau Gemini gagal atau timeout, pembaca cadangan tanpa AI (pola teks dan kata kunci judul bagian) mengambil alih. Hasilnya lebih sedikit dan kurang lengkap.

Pelamar tetap mengecek semua isian sebelum mengirim.

## Cara Jev menilai

**Prinsipnya.** Jev tidak membaca CV mentah. Jev menerima data kandidat yang sudah disaring dan diizinkan, plus daftar pertanyaan yang disusun dari persyaratan lowongan. Jev menjawab dengan angka beserta sebaran peluangnya, tanpa menulis alasan. Karena itu "alasan" yang tampil di Detail Kandidat adalah jawaban Jev per pertanyaan, apa adanya.

**Tiga jenis pertanyaan (Score, Choice, Noul):**

| Jenis | Jawaban | Dipakai untuk |
| :--- | :--- | :--- |
| `Score` | 1 dari 5 label: Tidak sesuai, Sedikit sesuai, Sebagian sesuai, Sebagian besar sesuai, Sesuai penuh atau melebihi (diubah ke skala 0 sampai 100) | 4 subskor dan skor akhir |
| `Choice` | Salah satu kategori | Tier kampus (Tier 1, 2, 3, atau di luar daftar) |
| `Noul` | Ya atau tidak (terpenuhi atau tidak), beserta peluangnya | Tiap kompetensi kunci dan kualifikasi |

**Lowongan reguler.** Jev menjawab semuanya dalam satu permintaan:

- **4 subskor (Score):**
  - Keahlian dan Kompetensi: kecocokan keahlian dan bahasa (termasuk sertifikat TOEFL, IELTS, TOEIC) dengan kompetensi kunci dan kualifikasi.
  - Pengalaman Kerja: relevansi bidang, lingkup, durasi, dan kedalaman.
  - Pendidikan dan IPK: jenjang, IPK, dan relevansi jurusan, plus tier kampus kalau Recruiter mengisi daftar tier.
  - Preferensi dan Kondisi Kerja: gaji yang diharapkan, domisili, model kerja, dan kesiapan ditempatkan.
- **Skor akhir (Score).** Jev menilai kecocokan keseluruhan dengan bobot dari Recruiter sebagai **pedoman**. Skor akhir bukan hasil rumus rata-rata berbobot. Persyaratan adalah bahan pertimbangan, bukan syarat gugur.
- **Tier kampus (Choice).** Jev mencocokkan nama atau singkatan kampus dengan daftar tier. Tier 1 bernilai paling tinggi, disusul Tier 2 dan Tier 3. Kampus di luar daftar tetap dinilai adil dari jenjang dan IPK.
- **Kompetensi dan kualifikasi (Noul).** Satu pertanyaan per butir. Hasilnya jadi dasar daftar kelebihan dan kekurangan. Jawaban dianggap terpenuhi bila peluang ya mencapai 60% atau lebih, dan belum terpenuhi bila 40% atau kurang.

**Aturan khusus:**

- **Fresh graduate:** yang dinilai adalah potensi dan proyek yang relevan, bukan lamanya pengalaman.
- **Nilai tambah:** kualifikasi berawalan "Nilai tambah:" hanya boleh menaikkan penilaian. Kalau tidak terpenuhi, penilaian tidak diturunkan.
- **Pendidikan tanpa IPK** (jenjang SMA atau SMK): tidak dihitung sebagai kekurangan.

**Lowongan program** (banyak opsi posisi):

1. Setiap opsi dinilai terpisah dengan skor kecocokan (Score), ditambah faktor terkuat dan terlemah (Choice) (jenjang, IPK, kompetensi kunci, kualifikasi, jurusan). Bobot dan tier kampus tidak dipakai.
2. Opsi utama ditentukan dari prioritas dan fallback 85% untuk opsi lain.
3. Untuk opsi utama, Jev menjawab 4 subskor sebagai rincian bagi Recruiter. Skor utama tidak berubah karenanya.

**Catatan penilaian.** Setiap penilaian disimpan lengkap: jawaban, versi rubrik (rule), model Jev, dan persyaratan lowongan saat itu. Kalau data kandidat, pertanyaan, dan lowongannya sama persis, sistem memakai catatan tersimpan dan tidak bertanya ulang. Pertanyaan ulang hanya terjadi kalau Recruiter meminta penilaian ulang. Kalau Jev tidak menjawab setelah beberapa percobaan, lamaran berstatus "Belum dinilai". Tidak ada mesin hitung cadangan.

## Aturan privasi

- Hanya data dari daftar izin yang boleh keluar ke Jev dan Gemini.
- CV mentah tidak dikirim ke mana pun. Pembacaan file dilakukan di server sendiri, dan yang keluar hanya teks tersaring tanpa nama, kontak, alamat, dan usia.
- Kontak kandidat tersimpan terenkripsi, dan setiap pembukaan kontak atau formulir oleh Recruiter dicatat.
- Berkas CV disimpan permanen, terenkripsi. Recruiter dan pelamar pemiliknya bisa mengunduhnya; pelamar lain tidak bisa. Pelamar juga bisa membuka formulir lamarannya sendiri (hanya baca, tanpa skor) dari "Lamaran Saya".
- Pelamar tidak melihat skor. Bobot dan tier kampus juga disembunyikan dari tampilan pelamar.
- Akun pelamar dan akun Recruiter terpisah.
