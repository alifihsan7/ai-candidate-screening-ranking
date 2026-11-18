import { test, expect, type Page } from '@playwright/test';

// Akun uji dibuat sebelum e2e: python -m src.cli create-user --username <...> --password-stdin
const HR_USER = process.env.E2E_HR_USER ?? 'hr.e2e@contoh.test';
const HR_PASSWORD = process.env.E2E_HR_PASSWORD ?? 'sandi-e2e-panjang';

const SAMPLE_CV = `Pengalaman Kerja:
PT Contoh Teknologi (Backend Engineer, 30 bulan)
Membangun REST API dengan Golang dan PostgreSQL.

Pendidikan:
S1 Teknik Informatika - Universitas Indonesia
IPK: 3.62 | Lulus Tahun 2021
TOEFL ITP: 560

Keahlian:
Golang, PostgreSQL, Docker, Git`;

const APPLICANT_PASSWORD = 'SandiPelamar8';

// Melamar wajib punya akun: setiap tes pelamar mulai dengan akun baru
async function registerApplicant(page: Page, email = `pelamar.${Date.now()}.${Math.random().toString(36).slice(2, 8)}@contoh.test`) {
  await expect(page.getByRole('heading', { name: 'Masuk Akun Pelamar' })).toBeVisible();
  await page.getByRole('button', { name: /Belum punya akun/ }).click();
  await page.getByLabel('Nama lengkap').fill('Pelamar Uji E2E');
  await page.getByLabel('Email').fill(email);
  await page.getByLabel('Kata sandi', { exact: true }).fill(APPLICANT_PASSWORD);
  await page.getByLabel('Ulangi kata sandi', { exact: true }).fill(APPLICANT_PASSWORD);
  await page.getByRole('checkbox', { name: /Saya menyetujui/ }).check();
  await page.getByRole('button', { name: 'Buat Akun' }).click();
  await expect(page.getByRole('tab', { name: 'Lamar Kerja' })).toBeVisible();
  return email;
}

async function loginHr(page: Page, user = HR_USER, password = HR_PASSWORD) {
  await page.goto('/recruiter');
  await expect(page.getByText('Masuk Halaman Recruiter')).toBeVisible();
  await page.getByLabel('Email').fill(user);
  await page.getByLabel('Kata sandi', { exact: true }).fill(password);
  await page.getByRole('button', { name: 'Masuk' }).click();
  await expect(page.getByRole('heading', { name: 'Daftar Kandidat' })).toBeVisible();
}

test.describe('Rekrutmen TIG - E2E', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/');
    await page.getByRole('button', { name: /Saya Pelamar/ }).click();
    await registerApplicant(page);
  });

  test('TC-01: App Header, Branding & Vacancy Selection', async ({ page }) => {
    await expect(page.locator('header')).toBeVisible();
    await expect(page.getByText('Rekrutmen TIG', { exact: true })).toBeVisible();

    await expect(page.getByText('Lowongan yang Dibuka')).toBeVisible();
    await expect(page.getByRole('heading', { name: 'Backend Developer' })).toBeVisible();
    await expect(page.getByRole('heading', { name: 'Business Analyst' })).toBeVisible();
    await expect(page.getByRole('heading', { name: 'Junior Data Analyst' })).toBeVisible();
    await expect(page.getByRole('heading', { name: 'Management Trainee - Information Technology' })).toBeVisible();

    // Lihat detail membuka halaman sendiri dengan alamat sendiri; kembali ke daftar
    await page.getByRole('link', { name: 'Lihat detail' }).first().click();
    await expect(page).toHaveURL(/\/lamar\/lowongan\/.+/);
    await expect(page.getByText('Pendidikan minimum')).toBeVisible();
    await page.getByRole('button', { name: 'Kembali ke daftar lowongan' }).click();
    await expect(page).toHaveURL(/\/lamar$/);
    await expect(page.getByText('Lowongan yang Dibuka')).toBeVisible();
  });

  test('TC-02: Applicant pastes CV text, reviews the form, and submits', async ({ page }) => {
    await page.getByRole('heading', { name: 'Backend Developer' }).click();

    const nextStepBtn = page.getByRole('button', { name: /Lanjut ke Unggah CV/i });
    await expect(nextStepBtn).toBeVisible();
    await nextStepBtn.click();

    await page.getByRole('button', { name: 'Tempel Teks CV' }).click();
    await page.getByLabel('Tempel isi CV kamu').fill(SAMPLE_CV);
    await page.getByRole('button', { name: 'Isi Formulir dari Teks Ini' }).click();

    await expect(page.getByRole('heading', { name: 'Formulir Lamaran' })).toBeVisible();
    await expect(page.getByText('Data pribadi tidak ikut dinilai')).toBeVisible();

    const campusInput = page.locator('input[placeholder="Nama kampus atau sekolah"]');
    await expect(campusInput).toHaveValue(/Universitas Indonesia/i);

    // Data diri tidak ada di teks CV, jadi diisi manual
    await page.locator('input[placeholder="Nama lengkap sesuai KTP"]').fill('Kandidat Uji E2E');
    await page.locator('input[placeholder="nama@email.com"]').fill('uji.e2e@contoh.test');
    await page.locator('input[placeholder="08xxxxxxxxxx"]').fill('080000000001');
    await page.locator('input[placeholder="Kota tempat tinggal sekarang"]').fill('Jakarta');
    await page.locator('input[inputmode="numeric"]').first().fill('12000000');

    // Kolom yang tidak ditemukan di CV harus kosong, bukan nilai karangan
    await expect(page.getByText(/Sebagian kolom diisi otomatis dari CV/i)).toBeVisible();

    const submitBtn = page.getByRole('button', { name: 'Kirim Lamaran' });
    await expect(submitBtn).toBeEnabled();
    await submitBtn.click();

    await expect(page.getByText('Lamaran Berhasil Dikirim')).toBeVisible();
    await expect(page.getByText('Backend Developer', { exact: true }).last()).toBeVisible();
    await page.getByRole('button', { name: 'Selesai' }).click();

    // Lamaran tercatat di akun pelamar, dengan tahap tanpa skor
    await page.getByRole('tab', { name: 'Lamaran Saya' }).click();
    await expect(page.getByText('Backend Developer', { exact: true })).toBeVisible();
    await expect(page.getByText('Lamaran sedang diseleksi')).toBeVisible();

    // Portal pelamar tidak punya jalan ke portal Recruiter; alamatnya tetap butuh login
    await expect(page.getByRole('button', { name: /Recruiter|Daftar Kandidat|Kelola Lowongan/ })).toHaveCount(0);
    await page.goto('/recruiter');
    await expect(page.getByText('Masuk Halaman Recruiter')).toBeVisible();
    await expect(page.getByRole('heading', { name: 'Daftar Kandidat' })).toHaveCount(0);
  });

  test('TC-03: HR Leaderboard, Anti-Bias Privacy Audit, and Protected PII Contact Access', async ({ page }) => {
    // 1. Masuk sebagai HR
    await loginHr(page);

    const table = page.locator('table');
    await expect(table).toBeVisible();

    // Verify table columns exist with actual component header labels
    await expect(page.getByRole('columnheader', { name: 'Lamaran' })).toBeVisible();
    await expect(page.getByRole('columnheader', { name: 'Kategori' })).toBeVisible();
    await expect(page.getByRole('columnheader', { name: 'Skor' })).toBeVisible();

    // Anti-Bias verification: No candidate personal contact info in main leaderboard table
    const tableText = await table.innerText();
    expect(tableText).not.toContain('@contoh.test');
    expect(tableText).not.toContain('080000000001');

    const viewDossierBtn = page.getByRole('button', { name: 'Lihat Detail' }).first();
    await expect(viewDossierBtn).toBeVisible();
    await viewDossierBtn.click();

    // Detail kandidat adalah halaman penuh dengan alamat sendiri
    await expect(page.getByRole('heading', { name: /Detail Kandidat:/ })).toBeVisible();
    await expect(page).toHaveURL(/\/recruiter\/kandidat\/APP-[A-Z0-9]+$/);
    await expect(
      page.getByText(/Skor per kriteria|Skor tiap posisi di program ini|Penilaian AI sedang berjalan/).first()
    ).toBeVisible();

    // HR mengubah status secara manual (Rule Bagian 6)
    await page.getByRole('button', { name: /^Seleksi$/ }).click();
    await page.getByRole('option', { name: 'Asesmen' }).click();
    await page.getByLabel('Catatan (opsional)').fill('Lolos seleksi berkas');
    await page.getByRole('button', { name: 'Simpan status' }).click();
    await expect(page.getByText(/Seleksi → Asesmen oleh hr\.e2e@contoh\.test\. Lolos seleksi berkas/)).toBeVisible();

    // HR dapat meminta penilaian ulang (Rule Bagian 1 poin 5)
    await page.getByRole('button', { name: 'Minta penilaian ulang' }).click();
    await expect(page.getByRole('button', { name: /^Asesmen$/ })).toBeVisible();

    await expect(page.getByText(/^Kelebihan \(/)).toBeVisible();

    const openFormBtn = page.getByRole('button', { name: 'Buka formulir' });
    await expect(openFormBtn).toBeVisible();
    await openFormBtn.click();

    await expect(page.getByText('Nama Lengkap', { exact: true })).toBeVisible();
    await expect(page.getByText('Nomor WhatsApp / HP')).toBeVisible();
    await expect(page.getByText('Alamat Email Aktif', { exact: true })).toBeVisible();
    await expect(page.getByText('Kota / Domisili Saat Ini', { exact: true })).toBeVisible();

    // Pop up: Escape menutup, fokus kembali ke tombol pembuka
    await expect(page.getByRole('dialog', { name: 'Formulir lamaran' })).toBeVisible();
    await page.keyboard.press('Escape');
    await expect(page.getByRole('dialog')).toHaveCount(0);
    await expect(openFormBtn).toBeFocused();

    // Muat ulang tetap di halaman detail kandidat yang sama
    const detailUrl = page.url();
    await page.reload();
    await expect(page.getByRole('heading', { name: /Detail Kandidat:/ })).toBeVisible();
    await expect(page).toHaveURL(detailUrl);

    await page.getByRole('button', { name: 'Kembali ke Daftar Kandidat' }).click();
    await expect(page).toHaveURL(/\/recruiter$/);
    await expect(page.getByRole('heading', { name: /Detail Kandidat:/ })).not.toBeVisible();
    await expect(page.getByRole('heading', { name: 'Daftar Kandidat' })).toBeVisible();

    // Tombol kembali browser membuka lagi detail kandidat
    await page.goBack();
    await expect(page).toHaveURL(detailUrl);
    await expect(page.getByRole('heading', { name: /Detail Kandidat:/ })).toBeVisible();
  });

  test('TC-04: Program vacancy scored against all options with system-assigned priorities', async ({ page }) => {
    await page.getByRole('heading', { name: 'Management Trainee - Information Technology' }).click();

    const nextStepBtn = page.getByRole('button', { name: /Lanjut ke Unggah CV/i });
    await expect(nextStepBtn).toBeVisible();
    await nextStepBtn.click();

    const manualBtn = page.getByRole('button', { name: /Isi Formulir Manual Tanpa CV/i });
    await expect(manualBtn).toBeVisible();
    await manualBtn.click();

    // Bagian program: urutan prioritas opsional (Rule Bagian 7)
    await expect(page.getByText('7. Urutan Prioritas Posisi Program (Opsional)')).toBeVisible();

    await page.locator('input[placeholder="Nama lengkap sesuai KTP"]').fill('Kandidat Program E2E');
    await page.locator('input[placeholder="nama@email.com"]').fill('program.e2e@contoh.test');
    await page.locator('input[placeholder="08xxxxxxxxxx"]').fill('080000000002');
    await page.locator('input[placeholder="Kota tempat tinggal sekarang"]').fill('Jakarta');
    await page.locator('input[placeholder="Nama kampus atau sekolah"]').fill('Institut Teknologi Bandung');
    await page.locator('input[placeholder="Nama jurusan"]').fill('Teknik Informatika');

    // Formulir kosong tidak lagi berisi nilai bawaan (G-02): isi jenjang, IPK,
    // tahun lulus, keahlian, dan gaji secara eksplisit.
    await page.getByRole('button', { name: 'Pilih jenjang...' }).click();
    await page.getByRole('option', { name: /Sarjana Terapan/ }).click();
    await page.locator('input[type="number"][step="0.01"]').first().fill('3.45');
    await page.locator('input[type="number"][min="1980"]').first().fill('2024');

    const skillInput = page.locator('input[placeholder*="Ketik keahlian"]');
    await skillInput.fill('Python');
    await skillInput.press('Enter');

    await page.locator('input[inputmode="numeric"]').first().fill('8000000');

    const companyInput = page.locator('input[placeholder="Nama perusahaan"]');
    if (await companyInput.isVisible()) {
      await companyInput.fill('PT Nusantara Solusi');
      await page.locator('input[placeholder="Jabatan"]').fill('Management Trainee Intern');
      await page.locator('textarea[placeholder*="Tugas, tanggung jawab"]').fill('Membantu koordinasi pengujian integrasi sistem.');
    }

    await page.getByRole('button', { name: 'Kirim Lamaran' }).click();

    await expect(page.getByText('Lamaran Berhasil Dikirim')).toBeVisible();
    await expect(page.getByText('Seleksi', { exact: true }).last()).toBeVisible();
  });

  test('TC-05: Opening from a portal vacancy link starts at CV upload', async ({ page }) => {
    await page.goto('/?vacancy=VAC-BA-02');
    await expect(page.getByText('Lowongan:')).toBeVisible();
    await expect(page.getByText('Business Analyst', { exact: true })).toBeVisible();
    await expect(page.getByRole('button', { name: /Isi Formulir Manual Tanpa CV/i })).toBeVisible();
    await expect(page.getByRole('button', { name: /Pilih Lowongan/i })).toHaveCount(0);
    await expect(page.getByRole('button', { name: 'Ubah Pilihan' })).toHaveCount(0);
  });

  test('TC-06: HR login rejects wrong password, then logs in and out', async ({ page }) => {
    await page.goto('/recruiter');
    await page.getByLabel('Email').fill(HR_USER);
    await page.getByLabel('Kata sandi', { exact: true }).fill('bukan-sandinya');
    await page.getByRole('button', { name: 'Masuk' }).click();
    await expect(page.getByRole('alert')).toContainText('Email atau kata sandi salah');

    await loginHr(page);
    // Breakdown 2.4: peran admin digabung ke HR, jadi HR melihat Kelola Lowongan
    await expect(page.getByRole('button', { name: 'Kelola Lowongan' })).toBeVisible();
    // Muat ulang tetap di portal Recruiter
    await page.reload();
    await expect(page.getByRole('heading', { name: 'Daftar Kandidat' })).toBeVisible();

    await page.getByRole('button', { name: 'Keluar' }).click();
    await expect(page.getByText('Masuk Halaman Recruiter')).toBeVisible();
  });

  test('TC-07: HR creates a vacancy; weights must total 100%', async ({ page }) => {
    await loginHr(page);
    await page.getByRole('button', { name: 'Kelola Lowongan' }).click();
    await expect(page.getByRole('heading', { name: 'Kelola Lowongan' })).toBeVisible();

    await page.getByRole('button', { name: 'Tambah lowongan' }).click();
    await page.getByLabel('Nama posisi *').fill('QA Engineer E2E');
    await page.getByLabel('Lokasi *').fill('Bandung');
    const competency = page.getByPlaceholder('Ketik kompetensi lalu Enter');
    await competency.fill('Selenium');
    await competency.press('Enter');
    await page.locator('input[inputmode="numeric"]').nth(0).fill('8000000');
    await page.locator('input[inputmode="numeric"]').nth(1).fill('12000000');

    // Bobot 50 + 35 + 15 + 10 = 110: simpan ditolak
    await page.getByLabel('Keahlian & Kompetensi (%)').fill('50');
    await expect(page.getByText('Total 110% (harus 100%)')).toBeVisible();
    await expect(page.getByRole('button', { name: 'Simpan lowongan' })).toBeDisabled();

    await page.getByLabel('Pengalaman Kerja (%)').fill('25');
    await expect(page.getByText('Total 100%', { exact: true })).toBeVisible();
    await page.getByRole('button', { name: 'Simpan lowongan' }).click();
    await expect(page.getByText('Lowongan QA Engineer E2E disimpan.')).toBeVisible();
    await expect(page.getByText('QA Engineer E2E', { exact: true })).toBeVisible();

    // Lowongan baru tampil di portal pelamar
    await page.goto('/lamar');
    await page.getByRole('button', { name: /Pilih Lowongan/i }).click();
    await expect(page.getByRole('heading', { name: 'QA Engineer E2E' })).toBeVisible();
  });

  test('TC-08: Campus list entry is suggested in the applicant form', async ({ page }) => {
    await loginHr(page);
    await page.getByRole('button', { name: 'Kelola Lowongan' }).click();
    await page.getByRole('tab', { name: 'Daftar Kampus' }).click();
    await expect(page.getByRole('heading', { name: 'Daftar Kampus' })).toBeVisible();

    await page.getByRole('button', { name: 'Tambah kampus' }).click();
    await page.getByLabel('Nama resmi *').fill('Politeknik Uji Saran E2E');
    await page.getByLabel('Singkatan / nama lain (pisahkan dengan koma)').fill('PUSE');
    await page.getByRole('button', { name: 'Simpan' }).click();
    await expect(page.getByText('Politeknik Uji Saran E2E disimpan.')).toBeVisible();

    // Di formulir pelamar, singkatan memunculkan saran nama resmi
    await page.goto('/lamar');
    await page.getByRole('button', { name: /Pilih Lowongan/i }).click();
    await page.getByRole('button', { name: /Lanjut ke Unggah CV/i }).click();
    await page.getByRole('button', { name: /Isi Formulir Manual Tanpa CV/i }).click();
    const campus = page.locator('input[placeholder="Nama kampus atau sekolah"]');
    await campus.fill('puse');
    await page.getByRole('option', { name: /Politeknik Uji Saran E2E/ }).click();
    await expect(campus).toHaveValue('Politeknik Uji Saran E2E');
  });

  test('TC-09: HR edits vacancy weights and campus tiers, and opens the campus list', async ({ page }) => {
    await loginHr(page);
    await page.getByRole('button', { name: 'Kelola Lowongan' }).click();
    await expect(page.getByRole('button', { name: 'Tambah lowongan' })).toBeVisible();

    await page.getByRole('button', { name: 'Ubah Junior Data Analyst' }).click();
    await expect(page.getByLabel('Keahlian & Kompetensi (%)')).toBeEnabled();
    const tier1 = page.getByLabel(/^Tier 1/);
    await tier1.fill('Universitas Tier Uji E2E');
    await tier1.press('Enter');
    await page.getByRole('button', { name: 'Simpan lowongan' }).click();
    await expect(page.getByText('Lowongan Junior Data Analyst disimpan.')).toBeVisible();

    await page.getByRole('tab', { name: 'Daftar Kampus' }).click();
    await expect(page.getByRole('heading', { name: 'Daftar Kampus' })).toBeVisible();
  });

  test('TC-PORTAL: signed-in portals have no menu to the other portal; the logo stays in its own portal', async ({ page }) => {
    // Portal pelamar (beforeEach sudah masuk): tidak ada menu Recruiter
    await expect(page).toHaveURL(/\/lamar$/);
    await expect(page.getByText('Portal Pelamar')).toBeVisible();
    await expect(page.getByRole('navigation', { name: 'Menu Recruiter' })).toHaveCount(0);

    // Logo di portal pelamar tetap di portal pelamar
    await page.getByRole('button', { name: 'Ke halaman pelamar' }).click();
    await expect(page).toHaveURL(/\/lamar$/);

    await page.goto('/');
    await page.getByRole('button', { name: /Masuk sebagai Recruiter/ }).click();
    await expect(page).toHaveURL(/\/recruiter$/);
    await expect(page.getByText('Masuk Halaman Recruiter')).toBeVisible();

    // Portal Recruiter setelah masuk: tidak ada jalan ke portal pelamar
    await loginHr(page);
    await expect(page.getByText('Portal Recruiter')).toBeVisible();
    await expect(page.getByRole('button', { name: /Lamar Kerja|Halaman Lamaran/ })).toHaveCount(0);
    await page.getByRole('button', { name: 'Kelola Lowongan' }).click();
    await expect(page).toHaveURL(/\/recruiter\/lowongan$/);

    // Tombol kembali browser
    await page.goBack();
    await expect(page).toHaveURL(/\/recruiter$/);
    await expect(page.getByRole('heading', { name: 'Daftar Kandidat' })).toBeVisible();
  });

  test('TC-ACCOUNT: applying needs an account; applicant sees own applications, logs out and back in', async ({ page }) => {
    await page.getByRole('tab', { name: 'Lamaran Saya' }).click();
    await expect(page.getByRole('heading', { name: 'Lamaran Saya' })).toBeVisible();
    await expect(page.getByText('Belum ada lamaran di akun ini.')).toBeVisible();

    await page.getByRole('button', { name: 'Keluar' }).click();
    await expect(page.getByRole('heading', { name: 'Masuk Akun Pelamar' })).toBeVisible();
    await expect(page.getByRole('tab', { name: 'Lamar Kerja' })).toHaveCount(0);

    const email = await (async () => {
      await page.getByRole('button', { name: 'Kembali' }).click();
      await page.getByRole('button', { name: /Saya Pelamar/ }).click();
      return registerApplicant(page);
    })();
    await page.getByRole('button', { name: 'Keluar' }).click();
    await page.getByLabel('Email').fill(email);
    await page.getByLabel('Kata sandi', { exact: true }).fill(APPLICANT_PASSWORD);
    await page.getByRole('button', { name: 'Masuk' }).click();
    await expect(page.getByRole('tab', { name: 'Lamar Kerja' })).toBeVisible();
  });

  test('TC-FORM: sign-up shows a live password checklist and per-field errors', async ({ page }) => {
    await page.getByRole('button', { name: 'Keluar' }).click();
    await page.getByRole('button', { name: /Belum punya akun/ }).click();

    // Kirim kosong: setiap kolom memberi pesan sendiri
    await page.getByRole('button', { name: 'Buat Akun' }).click();
    await expect(page.getByText('Nama lengkap wajib diisi.')).toBeVisible();
    await expect(page.getByText('Email wajib diisi.')).toBeVisible();
    await expect(page.getByText('Kata sandi wajib diisi.')).toBeVisible();
    await expect(page.getByText('Ulangi kata sandi.')).toBeVisible();
    await expect(page.getByText('Centang persetujuan ini untuk membuat akun.')).toBeVisible();
    await expect(page.getByLabel('Nama lengkap')).toBeFocused();

    await page.getByLabel('Email').fill('bukan-email');
    await expect(page.getByText('Format email belum benar, contoh: nama@email.com.')).toBeVisible();

    const password = page.getByLabel('Kata sandi', { exact: true });
    const rules = page.getByRole('list', { name: 'Syarat kata sandi' });
    await password.fill('abc');
    await expect(rules.getByText('(belum)')).toHaveCount(3);
    await password.fill('Abcdefg1');
    await expect(rules.getByText('(terpenuhi)')).toHaveCount(3);

    await page.getByLabel('Ulangi kata sandi', { exact: true }).fill('Abcdefg2');
    await expect(page.getByText('Kata sandi tidak sama.')).toBeVisible();
    await page.getByLabel('Ulangi kata sandi', { exact: true }).fill('Abcdefg1');
    await expect(page.getByText('Kata sandi sama')).toBeVisible();

    // Tombol mata menampilkan sandi
    await expect(password).toHaveAttribute('type', 'password');
    await page.getByRole('button', { name: 'Tampilkan kata sandi' }).first().click();
    await expect(password).toHaveAttribute('type', 'text');
  });
});
