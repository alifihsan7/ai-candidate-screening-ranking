# SPESIFIKASI TEKNIS & FORMULASI MATEMATIKA SISTEM SKRINING REKRUTMEN TIG
## Dokumen Arsitektur Rekayasa Perangkat Lunak, Model Evaluasi 4 Dimensi, & Tata Kelola AI Etis

```
Dokumen Acuan       : Rule Screening CV - TIG.pdf (Web Recruitment TIG)
Kode Referensi RFC  : SPEC-TIG-2026-RECRUIT-01
Komponen Sistem     : ai-candidate-screening-ranking
Versi Spesifikasi   : 1.0.0
Klasifikasi         : Production Engineering Specification & Mathematical Formulation
Arsitek / Penulis   : Sage (Principal Research Strategist) & Alif Ihsan
Ecosystem           : The Luminaries (Fleet Fleet ID: 2 - Sage)
Status              : Approved Technical Specification
```

---

## DAFTAR ISI
1. [Ringkasan Eksekutif & Aksioma Desain](#1-ringkasan-eksekutif--aksioma-desain)
2. [Arsitektur Alur Kerja Sistem (Pipeline Form-First)](#2-arsitektur-alur-kerja-sistem-pipeline-form-first)
3. [Formulasi Matematis Matriks Evaluasi 4 Dimensi](#3-formulasi-matematis-matriks-evaluasi-4-dimensi)
4. [Algoritma Pencocokan & Resolusi Tier Kampus](#4-algoritma-pencocokan--resolusi-tier-kampus)
5. [Logika & Mekanisme Evaluasi Program Multi-Posisi](#5-logika--mekanisme-evaluasi-program-multi-posisi)
6. [Protokol Kepatuhan Anti-Bias & Karantina Privasi Data (PII)](#6-protokol-kepatuhan-anti-bias--karantina-privasi-data-pii)
7. [Stratifikasi Tampilan Skor & Kedaulatan Keputusan Rekruter (Zero Auto-Reject)](#7-stratifikasi-tampilan-skor--kedaulatan-keputusan-rekruter-zero-auto-reject)
8. [Spesifikasi Model Data Pydantic v2](#8-spesifikasi-model-data-pydantic-v2)
9. [Matriks Pengujian & Verifikasi Kepatuhan (Quality Assurance & Test Suite)](#9-matriks-pengujian--verifikasi-kepatuhan-quality-assurance--test-suite)

---

## 1. RINGKASAN EKSEKUTIF & AKSIOMA DESAIN

Sistem penapisan kandidat berbasis kecerdasan buatan (*AI Candidate Screening & Ranking*) pada platform Web Recruitment TIG dirancang untuk mengatasi asimetri kognitif rekruter dalam menyaring ratusan hingga ribuan berkas lamaran kerja, tanpa mengorbankan keadilan (*fairness*), transparansi (*explainability*), dan kepatuhan hukum (*regulatory compliance*).

Mengacu pada dokumen otoritatif `Rule Screening CV - TIG.pdf`, perancangan sistem ini dibangun di atas 4 aksioma rekayasa perangkat lunak (*software engineering first-principles*):

### Aksioma 1: Paradigma Form-First vs Raw Unstructured CV Ingestion
> *"Model AI menilai data formulir terstruktur hasil verifikasi kandidat, bukan berkas PDF/Word mentah."*

* Masalah Fundamental OCR Langsung: Parsing langsung dari PDF tidak terstruktur rentan terhadap kegagalan visual hierarki (*multi-column confusion*), *text-flow corruption*, dan *keyword stuffing* yang disembunyikan dalam lapisan teks tak kasat mata.
* Solusi Form-First: Sistem melakukan ekstraksi awal menjadi draf formulir digital, namun mewajibkan kandidat meninjau, mengoreksi, dan mengonfirmasi validitas datanya sebelum diserahkan (*submitted*). Dengan demikian, data yang masuk ke mesin penilai AI adalah **data kanonikal yang telah divalidasi oleh pemilik data sendiri (*applicant-verified ground truth*)**.

### Aksioma 2: Pemisahan Persepsi Semantik & Agregasi Deterministik (*Separation of Concerns*)
> *"Model AI bertugas mengevaluasi derajat keselarasan semantik kualitatif; kode deterministik bertugas menjalankan aritmatika bobot, batas invarian, dan sanitasi data."*

* Large Language Model (LLM) tidak memiliki Arithmetic Logic Unit (ALU) yang andal dan rentan terhadap inkonsistensi pembulatan serta halusinasi numerik.
* Seluruh operasi pembobotan, normalisasi, pemetaan tier, dan penghitungan agregat akhir dikerjakan secara eksklusif oleh modul Python deterministik berpresisi tinggi (`scorer.py`).

### Aksioma 3: Kedaulatan Keputusan Manusia & Anti-Knockout (*Human-in-the-Loop*)
> *"Zero Automated Knockout: Sistem AI tidak pernah menolak atau meloloskan kandidat secara otomatis. Skor akhir adalah instrumen bantu navigasi prioritas, bukan gerbang eliminasi mandiri."*

* Tidak ada *passing grade* mutlak atau syarat gugur otomatis pada tahap inferensi. Seluruh kandidat yang telah mengirimkan formulir sah tercatat dalam status aktif awal (*Seleksi*).
* Rekruter manusia memegang wewenang tunggal untuk mengubah status kandidat ke tahapan berikutnya (*Asesmen*, *Interview*, *SPK*, atau *Ditolak*).

### Aksioma 4: Karantina Demografis Nir-Bias (*Demographic Quarantine & Privacy Isolation*)
> *"Atribut demografis dan identitas pribadi dilarang keras memasuki ruang komputasi evaluasi AI."*

* Atribut personal (usia, tanggal lahir, jenis kelamin, agama, nomor telepon, alamat email, dan tautan media sosial) disaring dan diisolasi secara permanen melalui lapisan sanitasi sebelum payload data dikirimkan ke mesin inferensi AI.

---

## 2. ARSITEKTUR ALUR KERJA SISTEM (PIPELINE FORM-FIRST)

Alur kerja dirancang secara modular dan linier, menjamin pelacakan audit (*audit trail*) pada setiap transisi status data kandidat.

```
┌────────────────────────────────────────────────────────────────────────────────────────┐
│                        PIPELINE FORM-FIRST EVALUASI KANDIDAT                           │
└────────────────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
                       [1. UNGGAH DOKUMEN CV]
               (Format didukung: PDF, DOCX; Opsional)
                                    │
                                    ▼
                      [2. INGESTION & EKSTRAKSI]
          (Ekstraksi heuristik/LLM parser memetakan teks berkas
       ke draf entitas: Profil, Riwayat Pendidikan, Pengalaman, Skill)
                                    │
                                    ▼
                  [3. VERIFIKASI & KOREKSI KANDIDAT]
        (Kandidat melihat form terstruktur, mengisi bidang yang kosong,
          mengoreksi kesalahan ekstraksi, dan menyetujui data akhir)
                                    │
                                    ▼
                  [4. PENGIRIMAN RESMI (SUBMISSION)]
            (Data formulir tersimpan di database dalam bentuk
            objek terstruktur kanonikal: `CandidateFormSubmission`)
                                    │
                                    ▼
                [5. GATEWAY SANITASI & KARANTINA BIAS]
       (Modul deterministik membuang identitas PII & atribut terlarang:
         Usia, TTL, Gender, Agama, No. HP, Email, Akun Sosial Media)
                                    │
                                    ▼
                   [6. MESIN PENILAIAN AI & DETERMINISTIK]
         ┌─────────────────────────────────────────────────────────┐
         │ A. Evaluasi Keselarasan Kualitatif Sub-Dimensi (AI)     │
         │ B. Resolusi Semantik Tier Kampus (Deterministik+NLP)    │
         │ C. Agregasi Terbobot & Perhitungan Skor 0–100 (Python)  │
         └─────────────────────────────────────────────────────────┘
                                    │
                                    ▼
                       [7. SINTESIS SCORE DOSSIER]
             (Skor Akhir, 4 Sub-Skor, Ringkasan Eksekutif,
                 Daftar Kelebihan & Catatan Kekurangan)
                                    │
                                    ▼
                       [8. WORKBENCH REKRUTER HR]
            (Visualisasi Kategori Warna: Hijau, Kuning, Merah.
           Pengurutan/Filter prioritas. Keputusan status mutlak:
            Seleksi ──► Asesmen ──► Interview ──► SPK / Ditolak)
```

---

## 3. FORMULASI MATEMATIS MATRIKS EVALUASI 4 DIMENSI

### 3.1. Persamaan Agregasi Global Terbobot
Skor total kecocokan kandidat ($S_{\text{final}} \in [0, 100]$) dihitung melalui kombinasi linier terbobot (*convex combination*) dari 4 dimensi penilaian:

$$S_{\text{final}} = \sum_{k=1}^{4} w_k \cdot s_k$$

Dengan batasan matematis tegas (*boundary constraints*):
$$\sum_{k=1}^{4} w_k = 1.0 \quad \text{di mana } w_k \ge 0, \; \forall k \in \{1, 2, 3, 4\}$$
$$s_k \in [0, 100], \; \forall k \in \{1, 2, 3, 4\}$$

Tabel Konfigurasi Default Bobot Dimensi:
| Indeks ($k$) | Dimensi Penilaian | Bobot Default ($w_k$) | Batasan Konfigurasi HR |
| :---: | :--- | :---: | :--- |
| **1** | **Keahlian & Kompetensi** | **40% ($0.40$)** | Dapat dikustomisasi per lowongan |
| **2** | **Pengalaman Kerja** | **35% ($0.35$)** | Dapat dikustomisasi per lowongan |
| **3** | **Pendidikan & IPK** | **15% ($0.15$)** | Dapat dikustomisasi per lowongan |
| **4** | **Preferensi & Kondisi Kerja** | **10% ($0.10$)** | Dapat dikustomisasi per lowongan |

*Catatan Sistem:* Administrator HR memiliki otoritas penuh mengubah vektor bobot $\mathbf{w} = [w_1, w_2, w_3, w_4]$ pada tingkat konfigurasi jabatan/lowongan, dengan syarat wajib validasi sistem: $\sum w_k = 1.0$.

---

### 3.2. Formulasi Dimensi 1: Keahlian & Kompetensi ($s_1$)
Dimensi ini mengukur derajat keselarasan penguasaan teknis, kecakapan umum, dan sertifikasi kecakapan bahasa pelamar terhadap profil kebutuhan jabatan.

$$s_1 = \lambda_{\text{skill}} \cdot s_{1,\text{skill}} + \lambda_{\text{lang}} \cdot s_{1,\text{lang}}$$

Di mana $\lambda_{\text{skill}} + \lambda_{\text{lang}} = 1.0$ (standar default: $\lambda_{\text{skill}} = 0.80, \lambda_{\text{lang}} = 0.20$; apabila lowongan tidak mensyaratkan bahasa asing khusus, $\lambda_{\text{skill}} = 1.00$).

#### 1. Komponen Keahlian Inti ($s_{1,\text{skill}}$)
Dihitung dari evaluasi kedalaman kecakapan (*proficiency level*) dan relevansi himpunan keahlian kandidat $\mathcal{K}_{\text{cand}}$ terhadap himpunan kompetensi kunci jabatan $\mathcal{K}_{\text{req}}$:

$$s_{1,\text{skill}} = 100 \times \left( \mu \cdot \frac{|\mathcal{K}_{\text{cand}} \cap \mathcal{K}_{\text{req}}|}{|\mathcal{K}_{\text{req}}|} + (1 - \mu) \cdot \text{Sim}_{\text{semantic}}(\mathcal{K}_{\text{cand}}, \mathcal{K}_{\text{req}}) \right)$$
dengan parameter penyeimbang $\mu \in [0, 1]$ (default: $0.5$).

#### 2. Komponen Kemampuan Bahasa Asing ($s_{1,\text{lang}}$)
Menilai kesesuaian skor tes terstandarisasi kandidat ($T$) terhadap ambang batas minimum posisi ($T_{\text{min}}$). Sistem menormalisasi jenis tes ke skala seragam $[0, 100]$ melalui fungsi pemetaan *piecewise linear*:

$$s_{1,\text{lang}} = 
\begin{cases} 
100, & \text{jika } T \ge T_{\text{target}} \\
70 + 30 \times \left(\frac{T - T_{\text{min}}}{T_{\text{target}} - T_{\text{min}}}\right), & \text{jika } T_{\text{min}} \le T < T_{\text{target}} \\
\max\left(30, 70 \times \frac{T}{T_{\text{min}}}\right), & \text{jika } 0 < T < T_{\text{min}} \\
50, & \text{jika tes tidak diisi, namun lowongan bersifat non-mandatory}
\end{cases}$$

Tabel Normalisasi Skor Sertifikasi Bahasa Internasional:
| Metrik Standar | Batas Minimum ($T_{\text{min}}$) | Target Kompetensi Unggul ($T_{\text{target}}$) |
| :--- | :---: | :---: |
| **TOEFL ITP / PBT** | 450 | 550 |
| **TOEFL iBT** | 45 | 85 |
| **IELTS Academic** | 5.0 | 7.0 |
| **TOEIC** | 550 | 800 |

---

### 3.3. Formulasi Dimensi 2: Pengalaman Kerja ($s_2$)
Dimensi ini mengevaluasi rekam jejak profesional melalui dua jalur komputasi (*evaluation paths*):

```
                                [Evaluasi Pengalaman Kerja]
                                             │
                       ┌─────────────────────┴─────────────────────┐
                       ▼                                           ▼
            [Jalur 1: Profesional]                      [Jalur 2: Fresh Graduate]
            (Kandidat Berpengalaman)                  (Posisi Entry-Level / Junior)
                       │                                           │
          Durasi, Relevansi Bidang,                   Potensi Akademik, Proyek Nyata,
          Skala Tanggung Jawab, Dampak                Portofolio Teknis, Kepemimpinan
```

#### Jalur 1: Profesional Berpengalaman (Experienced Track)
$$s_{2,\text{exp}} = \min\left(100, \; 100 \times \left[ 0.40 \cdot \Phi(D) + 0.35 \cdot R_{\text{domain}} + 0.25 \cdot I_{\text{scope}} \right]\right)$$

* $\Phi(D) = \min\left(1.0, \frac{\sum \text{Durasi Relevan (bulan)}}{D_{\text{req}}}\right)$: Rasio pemenuhan total durasi waktu kerja terhadap durasi minimum yang dipersyaratkan $D_{\text{req}}$.
* $R_{\text{domain}} \in [0.0, 1.0]$: Indeks relevansi domain industri dan kesamaan deskripsi peran kerja sebelumnya.
* $I_{\text{scope}} \in [0.0, 1.0]$: Kedalaman dampak, skala organisasi sebelumnya, kompleksitas tugas, dan kepemimpinan tim.

#### Jalur 2: Lulusan Baru / Fresh Graduate (Junior Track)
Sesuai aturan resmi TIG: *Kandidat lulusan baru yang melamar pada lowongan level junior/entry dinilai secara berkeadilan berbasis potensi, kedalaman proyek relevan, dan portofolio tugas akhir, tanpa dipenalti akibat nol bulan pengalaman kerja formal.*

$$s_{2,\text{fresh}} = 100 \times \left[ 0.45 \cdot \text{Score}_{\text{portfolio}} + 0.35 \cdot \text{Score}_{\text{academic\_projects}} + 0.20 \cdot \text{Score}_{\text{organization}} \right]$$

---

### 3.4. Formulasi Dimensi 3: Pendidikan & IPK ($s_3$)
Dimensi ini mengukur jenjang gelar formal, performa indeks prestasi kumulatif (IPK), keselarasan program studi (jurusan), dan bobot kampus target.

$$s_3 = \beta_{\text{deg}} \cdot s_{3,\text{deg}} + \beta_{\text{gpa}} \cdot s_{3,\text{gpa}} + \beta_{\text{major}} \cdot s_{3,\text{major}} + \beta_{\text{campus}} \cdot s_{3,\text{campus}}$$

#### Aturan Khusus Tier Kampus & Invarian Netralitas:
1. **Lowongan Reguler dengan Daftar Tier Aktif ($\mathcal{T} \neq \emptyset$):**
   * $\beta_{\text{deg}} = 0.25$
   * $\beta_{\text{gpa}} = 0.30$
   * $\beta_{\text{major}} = 0.25$
   * $\beta_{\text{campus}} = 0.20$
   (Total $\sum \beta_i = 1.0$)
2. **Invarian Netralisasi (Daftar Tier Kosong $\mathcal{T} = \emptyset$ ATAU Lowongan Multi-Posisi/Program):**
   Apabila HR tidak mengonfigurasi daftar kampus tier, atau pada lowongan program gabungan, **komponen kampus dinolkan secara mutlak ($\beta_{\text{campus}} = 0$)** dan bobot dialokasikan ulang secara proporsional agar kandidat dinilai murni berdasarkan capaian akademiknya:
   * $\beta_{\text{deg}} = 0.30$
   * $\beta_{\text{gpa}} = 0.40$
   * $\beta_{\text{major}} = 0.30$
   * $\beta_{\text{campus}} = 0.00$

#### Komponen Penilaian Akademik Spesifik:
1. **Jenjang Pendidikan ($s_{3,\text{deg}}$):**
   * Jenjang melampaui syarat (misal syarat D3, pelamar S1; atau syarat S1, pelamar S2): $s_{3,\text{deg}} = 100$
   * Jenjang setara dengan syarat: $s_{3,\text{deg}} = 90$
   * Jenjang di bawah syarat nominal: $s_{3,\text{deg}} = 50$ (bukan diskualifikasi otomatis, dinilai kompensasi kompetensinya)

2. **Indeks Prestasi Kumulatif ($s_{3,\text{gpa}}$):**
   Dihitung relatif terhadap IPK minimum persyaratan jabatan ($\text{IPK}_{\text{min}}$):
   $$s_{3,\text{gpa}} = 
   \begin{cases}
   100, & \text{jika } \text{IPK} \ge 3.75 \\
   85 + 15 \times \left(\frac{\text{IPK} - \text{IPK}_{\text{min}}}{3.75 - \text{IPK}_{\text{min}}}\right), & \text{jika } \text{IPK}_{\text{min}} \le \text{IPK} < 3.75 \\
   60 \times \left(\frac{\text{IPK}}{\text{IPK}_{\text{min}}}\right), & \text{jika } \text{IPK} < \text{IPK}_{\text{min}}
   \end{cases}$$

3. **Relevansi Jurusan ($s_{3,\text{major}}$):**
   * Jurusan kandidat tercantum dalam rekomendasi primer: $100$
   * Jurusan serumpun (misal: Sistem Informasi vs Informatika): $80$
   * Jurusan lintas disiplin dengan kompetensi teknis terbukti: $60$
   * Jurusan tidak beririsan: $40$

4. **Skor Komponen Tier Kampus ($s_{3,\text{campus}}$):**
   * Kampus terverifikasi pada **Tier 1**: $s_{3,\text{campus}} = 100$
   * Kampus terverifikasi pada **Tier 2**: $s_{3,\text{campus}} = 75$
   * Kampus terverifikasi pada **Tier 3**: $s_{3,\text{campus}} = 50$
   * Kampus terakreditasi di luar daftar target: $s_{3,\text{campus}} = 25$ *(Nilai dasar adil, tidak dinolkan)*

---

### 3.5. Formulasi Dimensi 4: Preferensi & Kondisi Kerja ($s_4$)
Dimensi ini mengevaluasi keselarasan ekspektasi finansial dan kesiapan operasional kandidat terhadap kapabilitas organisasi:

$$s_4 = 0.40 \cdot s_{4,\text{salary}} + 0.35 \cdot s_{4,\text{domicile}} + 0.25 \cdot s_{4,\text{reloc}}$$

1. **Kesesuaian Ekspektasi Gaji ($s_{4,\text{salary}}$):**
   Berdasarkan batas anggaran gaji posisi $[\text{Sal}_{\text{min}}, \text{Sal}_{\text{max}}]$ dan gaji yang diminta kandidat ($G_{\text{exp}}$):
   $$s_{4,\text{salary}} = 
   \begin{cases}
   100, & \text{jika } G_{\text{exp}} \le \text{Sal}_{\text{max}} \\
   \max\left(20, \; 100 - 100 \times \frac{G_{\text{exp}} - \text{Sal}_{\text{max}}}{\text{Sal}_{\text{max}}}\right), & \text{jika } G_{\text{exp}} > \text{Sal}_{\text{max}}
   \end{cases}$$

2. **Kesesuaian Domisili & Model Kerja ($s_{4,\text{domicile}}$):**
   * Model Kerja **Remote**: $s_{4,\text{domicile}} = 100$ (Bebas lokasi)
   * Model Kerja **Hybrid / WFO**:
     * Domisili satu kota/kabupaten dengan lokasi kerja: $100$
     * Domisili kawasan komuter / aglomerasi (misal: Bodetabek vs Jakarta): $85$
     * Domisili luar kota / luar pulau: $50$ (bergantung pada komponen relokasi)

3. **Kesiapan Penempatan & Relokasi ($s_{4,\text{reloc}}$):**
   * Kandidat menyatakan bersedia ditempatkan di mana saja: $100$
   * Kandidat bersedia relokasi dengan syarat/fasilitas: $75$
   * Kandidat tidak bersedia relokasi ke lokasi penugasan: $30$

---

## 4. ALGORITMA PENCOCOKAN & RESOLUSI TIER KAMPUS

### 4.1. Prinsip Operasional & Boundary Condition
1. **Konfigurasi Spesifik Lowongan**: Daftar universitas Tier 1, Tier 2, dan Tier 3 dikelola per lowongan pekerjaan oleh tim HR melalui antarmuka *Target Pendidikan*.
2. **Ketiadaan Tiering pada Program Gabungan**: Lowongan bertipe program gabungan / multi-posisi dikecualikan secara sistemik dari penilaian tier kampus.
3. **Penyelarasan Nama Semantik (Semantic & Alias Matching)**: Kandidat sering menginput nama institusi dalam bentuk akronim, singkatan lokal, atau penamaan lama (contoh: "UI", "Univ Indonesia", "Universitas Indonesia, Depok"). Sistem menerapkan pencocokan toleran multi-tahap.
4. **Master Registry Independen**: Sistem memelihara tabel master nama kampus dan akronim kanonikal yang digunakan sebagai saran (*typeahead*) pada formulir pelamar, namun tabel master ini **tidak menyimpan data tier**.

### 4.2. Algoritma Dua Tahap: Resolusi & Klasifikasi Tier
```
Input:
  - raw_campus_str (String): Input teks institusi dari formulir kandidat
  - tier_config (Object): { tier_1: Set[String], tier_2: Set[String], tier_3: Set[String] }
  - master_catalog (List[CampusEntity]): Katalog kanonikal institusi nasional & singkatan

Output:
  - tier_classification (Enum: TIER_1, TIER_2, TIER_3, UNLISTED, NEUTRALIZED)
  - campus_score (Integer: 100, 75, 50, 25, atau 0)
```

```python
def resolve_campus_tier(
    raw_campus_str: str,
    tier_config: CampusTierConfig,
    is_program_vacancy: bool
) -> tuple[CampusTierLevel, int]:
    # 1. Invarian Lowongan Program atau Daftar Tier Kosong
    if is_program_vacancy or tier_config.is_empty():
        return CampusTierLevel.NEUTRALIZED, 0

    # 2. Normalisasi Teks Dasar (NFKC, Lowercase, Hapus Tanda Baca Titik/Koma)
    normalized_input = clean_text(raw_campus_str)

    # 3. Pencocokan Kanonikal melalui Master Alias
    canonical_name = match_canonical_name(normalized_input) # Resolusi "UI" -> "Universitas Indonesia"

    # 4. Evaluasi Derajat Keanggotaan Set (Hierarki Tier 1 -> Tier 2 -> Tier 3)
    for tier_level, target_set, score in [
        (CampusTierLevel.TIER_1, tier_config.tier_1_institutions, 100),
        (CampusTierLevel.TIER_2, tier_config.tier_2_institutions, 75),
        (CampusTierLevel.TIER_3, tier_config.tier_3_institutions, 50),
    ]:
        for target in target_set:
            clean_target = clean_text(target)
            # Evaluasi kesamaan token atau substring semantik
            if clean_target == canonical_name or clean_target in canonical_name or canonical_name in clean_target:
                return tier_level, score
            # Evaluasi kesamaan Levenshtein / Token-Sort Fuzzy jika > 88%
            if fuzzy_similarity(canonical_name, clean_target) >= 0.88:
                return tier_level, score

    # 5. Fallback Kampus Terakreditasi Luar Daftar Target
    return CampusTierLevel.UNLISTED, 25
```

---

## 5. LOGIKA & MEKANISME EVALUASI PROGRAM MULTI-POSISI

Program gabungan (seperti *Management Trainee*, *Graduate Development Program*, atau lowongan multi-trek) memungkinkan kandidat dievaluasi terhadap seluruh opsi posisi dalam program secara serentak.

### 5.1. Spesifikasi Teknis Evaluasi Multi-Posisi
1. **Profil Kriteria Sederhana**: Evaluasi tidak menggunakan bobot kriteria kustom 4 dimensi, melainkan menggunakan ringkasan profil posisi:
   * Jenjang Pendidikan Minimum
   * IPK Minimum
   * Jurusan Rekomendasi
   * Kualifikasi & Kompetensi Kunci
2. **Penentuan Prioritas Opsi**:
   * **Kasus A (Pilihan Terarah)**: Kandidat telah menetapkan urutan preferensi prioritas (Prioritas 1 dan Prioritas 2). Skor utama pada *dashboard* HR diambil dari skor evaluasi terhadap **Prioritas 1**, sementara posisi lainnya disimpan sebagai skor komparatif dan audit.
   * **Kasus B (Penetapan Otomatis)**: Kandidat tidak mengisi urutan pilihan. Sistem secara otomatis menjalankan evaluasi ke semua opsi dan menetapkan 2 posisi dengan nilai kecocokan tertinggi sebagai **Prioritas 1 Rekomendasi** dan **Prioritas 2 Rekomendasi**.

### 5.2. Formulasi Fallback Evaluasi Hilang (85% Score Rule)
Apabila salah satu opsi posisi di dalam program gabungan tidak diproses atau gagal memperoleh skor inferensi dari model AI (akibat kendala kuota inferensi, kegagalan pemanggilan model, atau konfigurasi parsial), sistem memberlakukan aturan fallback matematis resmi:

$$S(P_{\text{unprocessed}}) = \text{round}\left( 0.85 \times S_{\text{primary}} \right)$$

Di mana:
* $S_{\text{primary}}$ adalah skor evaluasi pada posisi pilihan prioritas utama.
* Nilai dibulatkan ke bilangan bulat terdekat (*nearest integer*).
* Sistem wajib menyematkan label audit eksplisit pada *dossier*:
  `explanation = "[FALLBACK_85_PERCENT] Nilai dihasilkan secara deterministik 85% dari skor posisi utama karena evaluasi model AI spesifik posisi ini tidak tersedia."`

---

## 6. PROTOKOL KEPATUHAN ANTI-BIAS & KARANTINA PRIVASI DATA (PII)

Untuk memastikan keadilan sistemik (*algorithmic fairness*) dan kepatuhan terhadap regulasi ketenagakerjaan serta pelindungan data pribadi (UU PDP), platform menerapkan **Karantina Informasi Pribadi (PII Isolation Gate)**.

### 6.1. Atribut Terlarang (Strict Forbidden Attributes)
Atribut-atribut berikut **dilarang mutlak** dikirimkan ke mesin inferensi AI atau digunakan dalam formula penilaian apa pun:
1. **Tanggal Lahir / Usia** (`birth_date`, `age`)
2. **Jenis Kelamin / Gender** (`gender`, `sex`)
3. **Agama / Kepercayaan** (`religion`, `faith`)
4. **Kontak Pribadi**: Nomor telepon/WhatsApp (`phone_number`), Alamat Surel (`email_address`)
5. **Media Sosial**: Tautan profil media sosial pribadi (`linkedin_url`, `instagram_url`, `twitter_handle`, dll.)

### 6.2. Mekanisme Karantina Struktural (Sanitizer Middleware)
Data formulir yang masuk dipisahkan menjadi dua objek berbeda pada memori kerja:
1. `CandidatePrivateProfile` (Tersimpan terenkripsi di basis data, hanya dapat dibuka oleh HR manusia pada tahap akhir *Offering/SPK*).
2. `CandidatePublicEvaluationPayload` (Data sanitasi murni yang diteruskan ke mesin penilai).

```
[Formulir Kandidat Lengkap]
           │
           ▼
┌────────────────────────────────────────────────────────┐
│           SANITIZER & PRIVACY QUARANTINE GATE          │
├──────────────────────────┬─────────────────────────────┤
│ Disimpan di Ruang Aman   │ Diteruskan ke AI Evaluator  │
│ (Terenkripsi - Database) │ (Payload Bersih Tanpa Bias) │
├──────────────────────────┼─────────────────────────────┤
│ • Nama Lengkap Pelamar   │ • Riwayat Pendidikan        │
│ • Tanggal Lahir / Usia   │ • IPK & Gelar               │
│ • Jenis Kelamin          │ • Riwayat Pekerjaan         │
│ • Agama                  │ • Daftar Keahlian / Skills  │
│ • Nomor Telepon / HP     │ • Sertifikat Bahasa Asing   │
│ • Alamat Email           │ • Portofolio & Proyek       │
│ • Profil Media Sosial    │ • Ekspektasi Gaji & Lokasi  │
└──────────────────────────┴─────────────────────────────┘
```

---

## 7. STRATIFIKASI TAMPILAN SKOR & KEDAULATAN KEPUTUSAN REKRUTER (ZERO AUTO-REJECT)

### 7.1. Kategori Rentang Visual Skor HR
Skor evaluasi diklasifikasikan ke dalam 4 pita visual (*visual badge categories*) untuk memudahkan pemilahan beban kognitif rekruter:

| Kategori Skor | Rentang Skor Numerik | Indikator Visual UI | Makna Operasional HR |
| :---: | :---: | :---: | :--- |
| **Tinggi** | **$S \ge 80$** | 🟢 Lencana Hijau (*High Match*) | Kandidat sangat selaras dengan kualifikasi; prioritas pertama review. |
| **Sedang** | **$50 \le S \le 79$** | 🟡 Lencana Kuning (*Moderate Match*) | Kandidat memenuhi kompetensi pokok; relevan untuk telaah portofolio. |
| **Rendah** | **$S < 50$** | 🔴 Lencana Merah (*Low Match*) | Kesenjangan kualifikasi cukup tinggi; telaah cadangan. |
| **Belum Dinilai** | **`None` / Null** | ⚪ Lencana Abu-abu (*Pending*) | Berkas formulir baru dikirim atau dalam antrean pemrosesan. |

### 7.2. State Machine Transisi Status Rekrutmen
**Aturan Invarian**: AI tidak memiliki wewenang memindahkan kandidat ke status `Ditolak` atau `Lulus`. Semua kandidat memulai di status `Seleksi`.

```
                    [SUBMIT FORMULIR KANDIDAT]
                                │
                                ▼
                       Status: [SELEKSI] ◄────────────────┐
                                │                         │
                                ▼                         │
                    [AI Menghitung Skor 0-100]            │ Re-evaluasi
                                │                         │ (Permintaan HR)
                                ▼                         │
                  [HR Meninjau Dossier & Skor] ───────────┘
                                │
       ┌────────────────────────┼────────────────────────┐
       ▼                        ▼                        ▼
Status: [ASESMEN]        Status: [INTERVIEW]      Status: [DITOLAK]
       │                        │                 (Manual oleh HR)
       └────────────────────────┼────────────────────────┘
                                ▼
                           Status: [SPK]
                      (Offering / Surat Perjanjian)
```

---

## 8. SPESIFIKASI MODEL DATA PYDANTIC V2

Implementasi referensi backend wajib mematuhi skema kontrak data Pydantic v2 berikut (`schemas/screening_models.py`):

```python
"""
TIG Recruitment Screening - Canonical Pydantic v2 Models
Kode Referensi RFC: SPEC-TIG-2026-RECRUIT-01
"""

from __future__ import annotations
from enum import Enum
from typing import List, Optional, Dict, Annotated
from pydantic import BaseModel, Field, field_validator, model_validator


# ============================================================================
# 1. ENUMERASI STATUS & KLASIFIKASI SISTEM
# ============================================================================

class WorkModel(str, Enum):
    WFO = "WFO"
    HYBRID = "HYBRID"
    REMOTE = "REMOTE"

class EducationLevel(str, Enum):
    SMA_SMK = "SMA/SMK"
    D3 = "D3"
    D4_S1 = "D4/S1"
    S2 = "S2"
    S3 = "S3"
    ALL = "SEMUA_JENJANG"

class CampusTierLevel(str, Enum):
    TIER_1 = "TIER_1"
    TIER_2 = "TIER_2"
    TIER_3 = "TIER_3"
    UNLISTED = "UNLISTED"
    NEUTRALIZED = "NEUTRALIZED"

class VisualScoreBand(str, Enum):
    TINGGI = "Tinggi"      # >= 80
    SEDANG = "Sedang"      # 50 - 79
    RENDAH = "Rendah"      # < 50
    BELUM = "Belum Dinilai"

class RecruitmentStage(str, Enum):
    SELEKSI = "Seleksi"
    ASESMEN = "Asesmen"
    INTERVIEW = "Interview"
    SPK = "SPK"
    DITOLAK = "Ditolak"

class LanguageTestType(str, Enum):
    TOEFL_ITP = "TOEFL_ITP"
    TOEFL_IBT = "TOEFL_IBT"
    IELTS = "IELTS"
    TOEIC = "TOEIC"
    OTHER = "OTHER"


# ============================================================================
# 2. MODEL FORMULIR DATA TERSTRUKTUR KANDIDAT (FORM-FIRST GROUND TRUTH)
# ============================================================================

class LanguageCertification(BaseModel):
    test_type: LanguageTestType = Field(..., description="Jenis tes kecakapan bahasa terstandarisasi")
    score: float = Field(..., ge=0, description="Skor pencapaian sertifikasi")
    certificate_year: Optional[int] = Field(None, ge=1990, le=2030)

class EducationHistory(BaseModel):
    institution_name: str = Field(..., min_length=2, description="Nama perguruan tinggi / sekolah")
    degree_level: EducationLevel = Field(..., description="Jenjang gelar pendidikan")
    major: str = Field(..., min_length=2, description="Program studi / jurusan")
    gpa: float = Field(..., ge=0.0, le=4.0, description="Indeks Prestasi Kumulatif (skala 4.0)")
    graduation_year: int = Field(..., ge=1970, le=2035)

class WorkExperience(BaseModel):
    company_name: str = Field(..., min_length=1)
    job_title: str = Field(..., min_length=2)
    duration_months: int = Field(..., ge=0, description="Durasi dalam bulan")
    job_scope_description: str = Field(..., description="Uraian tanggung jawab, lingkup kerja, dan pencapaian")

class CandidateProjectPortfolio(BaseModel):
    project_name: str = Field(..., min_length=2)
    role_description: str = Field(..., min_length=5)
    technologies_used: List[str] = Field(default_factory=list)
    project_url: Optional[str] = None

class CandidatePreference(BaseModel):
    expected_salary: float = Field(..., ge=0, description="Ekspektasi gaji kotor bulanan (IDR)")
    current_domicile: str = Field(..., description="Kota / Kabupaten tempat tinggal saat ini")
    willing_to_relocate: bool = Field(default=True, description="Kesiapan relokasi / penempatan")

# --- Model Karantina Informasi Pribadi (PII) ---
class QuarantinedPersonalInfo(BaseModel):
    """
    Data yang dikarantina secara deterministik.
    Dilarang dialirkan ke mesin penalaran / prompt evaluasi AI.
    """
    candidate_id: str
    full_name: str
    phone_number: str
    email_address: str
    birth_date: Optional[str] = None
    gender: Optional[str] = None
    religion: Optional[str] = None
    social_media_links: List[str] = Field(default_factory=list)

# --- Model Data Formulir Pelamar yang Divalidasi ---
class CandidateFormSubmission(BaseModel):
    """
    Entitas data formulir sah yang telah diverifikasi dan dikirim kandidat.
    """
    application_id: str = Field(..., description="ID Unik Surat Lamaran")
    vacancy_id: str = Field(..., description="ID Posisi / Lowongan yang dilamar")
    is_fresh_graduate: bool = Field(default=False)
    educations: List[EducationHistory] = Field(..., min_length=1)
    experiences: List[WorkExperience] = Field(default_factory=list)
    portfolios: List[CandidateProjectPortfolio] = Field(default_factory=list)
    skills: List[str] = Field(..., min_length=1, description="Daftar keahlian teknis dan fungsional")
    languages: List[LanguageCertification] = Field(default_factory=list)
    preference: CandidatePreference
    priority_choice: Optional[int] = Field(None, ge=1, le=2, description="Pilihan prioritas untuk lowongan program")


# ============================================================================
# 3. MODEL PERSYARATAN LOWONGAN KERJA (JOB REQUIREMENTS)
# ============================================================================

class DimensionWeights(BaseModel):
    weight_skills: float = Field(0.40, ge=0.0, le=1.0)
    weight_experience: float = Field(0.35, ge=0.0, le=1.0)
    weight_education: float = Field(0.15, ge=0.0, le=1.0)
    weight_preference: float = Field(0.10, ge=0.0, le=1.0)

    @model_validator(mode="after")
    def verify_sum_to_one(self) -> DimensionWeights:
        total = round(self.weight_skills + self.weight_experience + self.weight_education + self.weight_preference, 4)
        if abs(total - 1.0) > 1e-4:
            raise ValueError(f"Total bobot 4 dimensi wajib bernilai 1.0 (100%), nilai saat ini: {total}")
        return self

class CampusTierConfig(BaseModel):
    tier_1_institutions: List[str] = Field(default_factory=list)
    tier_2_institutions: List[str] = Field(default_factory=list)
    tier_3_institutions: List[str] = Field(default_factory=list)

    def is_empty(self) -> bool:
        return (len(self.tier_1_institutions) == 0 and 
                len(self.tier_2_institutions) == 0 and 
                len(self.tier_3_institutions) == 0)

class JobPositionRequirement(BaseModel):
    vacancy_id: str
    position_title: str
    is_program_vacancy: bool = Field(default=False, description="True jika program gabungan / multi-posisi")
    required_education_level: EducationLevel = Field(default=EducationLevel.D4_S1)
    minimum_gpa: float = Field(3.00, ge=0.0, le=4.0)
    recommended_majors: List[str] = Field(default_factory=list)
    required_experience_months: int = Field(0, ge=0)
    key_competencies: List[str] = Field(..., min_length=1)
    key_qualifications: List[str] = Field(default_factory=list)
    work_location: str = Field(..., description="Lokasi penugasan (contoh: Jakarta Selatan)")
    work_model: WorkModel = Field(default=WorkModel.WFO)
    salary_bracket_min: float = Field(..., ge=0)
    salary_bracket_max: float = Field(..., ge=0)
    weights: DimensionWeights = Field(default_factory=DimensionWeights)
    campus_tiers: CampusTierConfig = Field(default_factory=CampusTierConfig)

    @model_validator(mode="after")
    def verify_salary_bracket(self) -> JobPositionRequirement:
        if self.salary_bracket_min > self.salary_bracket_max:
            raise ValueError("salary_bracket_min tidak boleh melampaui salary_bracket_max")
        return self


# ============================================================================
# 4. MODEL KELUARAN EVALUASI & SINTESIS SKOR (SCORE DOSSIER)
# ============================================================================

class SubScoreDetail(BaseModel):
    score_skills: float = Field(..., ge=0.0, le=100.0, description="Keahlian & Kompetensi (Sub-skor 1)")
    score_experience: float = Field(..., ge=0.0, le=100.0, description="Pengalaman Kerja (Sub-skor 2)")
    score_education: float = Field(..., ge=0.0, le=100.0, description="Pendidikan & IPK (Sub-skor 3)")
    score_preference: float = Field(..., ge=0.0, le=100.0, description="Preferensi & Kondisi Kerja (Sub-skor 4)")

class CandidateScoreDossier(BaseModel):
    application_id: str
    vacancy_id: str
    final_score: int = Field(..., ge=0, le=100, description="Skor Agregat Akhir (0-100, dibulatkan)")
    visual_band: VisualScoreBand = Field(..., description="Klasifikasi visual untuk filter dan antarmuka HR")
    sub_scores: SubScoreDetail
    resolved_campus_tier: CampusTierLevel = Field(default=CampusTierLevel.NEUTRALIZED)
    executive_summary: str = Field(..., min_length=10, description="Ringkasan eksekutif kecocokan kandidat")
    kelebihan: List[str] = Field(..., min_length=1, description="Daftar keunggulan & kekuatan utama kandidat")
    kekurangan: List[str] = Field(..., min_length=1, description="Daftar catatan kesenjangan & kekurangan kandidat")
    evaluation_stage: RecruitmentStage = Field(default=RecruitmentStage.SELEKSI)

    @classmethod
    def compute_visual_band(cls, score: int) -> VisualScoreBand:
        if score >= 80:
            return VisualScoreBand.TINGGI
        elif score >= 50:
            return VisualScoreBand.SEDANG
        else:
            return VisualScoreBand.RENDAH

class PositionOptionScore(BaseModel):
    position_title: str
    score: int = Field(..., ge=0, le=100)
    priority_level: int = Field(..., ge=1, le=2)
    is_fallback_score: bool = Field(default=False)
    brief_rationale: str

class MultiPositionProgramDossier(BaseModel):
    application_id: str
    program_id: str
    primary_position_title: str
    primary_score: int = Field(..., ge=0, le=100)
    primary_visual_band: VisualScoreBand
    ranked_options: List[PositionOptionScore] = Field(..., min_length=1)
    executive_summary: str

# ============================================================================
# 5. ALIAS KANONIKAL TIPE DATA INTI (COMPLIANCE MAPPING)
# ============================================================================
CandidateForm = CandidateFormSubmission
JobRequirements = JobPositionRequirement
ScoreDossier = CandidateScoreDossier
```

---

## 9. MATRIKS PENGUJIAN & VERIFIKASI KEPATUHAN (QUALITY ASSURANCE & TEST SUITE)

Setiap perubahan kode backend pada repositori `ai-candidate-screening-ranking` wajib lolos uji terhadap skenario pengujian unit (*test cases*) berikut:

| ID Uji | Domain Pengujian | Kondisi Masukan | Hasil yang Diharapkan (*Expected Invariant*) | Status Kepatuhan |
| :---: | :--- | :--- | :--- | :---: |
| **TC-01** | **Invarian Bobot Dimensi** | Modifikasi konfigurasi bobot HR: $0.40 + 0.35 + 0.15 + 0.15 = 1.05$ | Sistem melempar `ValidationError` Pydantic; perubahan ditolak server. | **MANDATORY** |
| **TC-02** | **Netralitas Tier Kampus** | Lowongan dengan `tier_institutions` kosong ($\mathcal{T} = \emptyset$) | $\beta_{\text{campus}} = 0$; skor komponen kampus tidak mempengaruhi nilai akhir; bobot jenjang, IPK, dan jurusan ternormalisasi penuh. | **MANDATORY** |
| **TC-03** | **Keadilan Fresh Graduate** | Pelamar *fresh graduate* pada lowongan junior dengan `experience_months = 0` | Jalur $s_{2,\text{fresh}}$ dieksekusi; pelamar dinilai dari portofolio & proyek; tidak ada penalti nol durasi kerja. | **MANDATORY** |
| **TC-04** | **Fallback Multi-Posisi (85%)** | Opsi posisi kedua pada program MT tidak dievaluasi oleh model AI; skor utama = 82 | Skor opsi kedua deterministik: $\text{round}(0.85 \times 82) = 70$; atribut `is_fallback_score=True` terpasang. | **MANDATORY** |
| **TC-05** | **Isolasi Privasi Anti-Bias** | Payload formulir mengandung Usia (24), Gender (P), Agama (Islam), No. HP, dan Email | Layer karantina memisahkan PII; payload yang dikirim ke LLM terbukti bebas 100% dari atribut terlarang. | **MANDATORY** |
| **TC-06** | **Zero Auto-Reject** | Kandidat memperoleh skor akhir rendah ($S = 32$; Kategori Merah) | Status awal tetap `RecruitmentStage.SELEKSI`; sistem dilarang mengubah status menjadi `DITOLAK` secara otomatis. | **MANDATORY** |
| **TC-07** | **Resolusi Alias Kampus** | Input kandidat: `"ITB"` atau `"Institut Teknologi Bandung, Ganesha"` | Algoritma mencocokkan institusi ke entitas kanonikal `"Institut Teknologi Bandung"`; skor Tier 1 ($100$) terpasang. | **MANDATORY** |

---

## 10. KESIMPULAN ARSITEKTUR & ARAHAN TAHAP REKAYASA BERIKUTNYA

Spesifikasi teknis ini secara tuntas menerjemahkan seluruh aturan normatif dalam `Rule Screening CV - TIG.pdf` menjadi konstruksi rekayasa perangkat lunak yang presisi, deterministik, dan terlindungi dari bias algoritmik.

### Rekomendasi Alur Delegasi Luminary:
1. **Zephyr (Software Architect & Backend Engineer)**:
   * Mengimplementasikan modul Pydantic `schemas/screening_models.py` sesuai bab 8.
   * Mengimplementasikan modul perhitungan deterministik `core/scorer.py` sesuai formulasi matematika bab 3.
   * Membangun modul *lookup* dan normalisasi kampus `core/campus_resolver.py` sesuai bab 4.
2. **Pythia (Data Scientist & Evaluation Engineer)**:
   * Mengembangkan *test fixture* dan menjalankan matriks verifikasi pengujian `tests/test_tig_spec_compliance.py` (Bab 9).
3. **Iris (Tactile UI & Interaction Designer)**:
   * Memastikan antarmuka visual HR menampilkan lencana warna (Hijau, Kuning, Merah, Abu-abu) tanpa elemen pemicu *bias framing*, serta menjaga kontrol manual pemindahan tahapan kandidat.
4. **Aegis (Security & Boundary Auditor)**:
   * Mengaudit *quarantine gate* untuk menjamin nol kebocoran PII pada *log telemetry* dan panggilan API model AI.
