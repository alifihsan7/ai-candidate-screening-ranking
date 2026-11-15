import { test, expect, type Page } from '@playwright/test';

// Akun uji dibuat sebelum e2e: python -m src.cli create-user --username <...> --role hr --password-stdin
const HR_USER = process.env.E2E_HR_USER ?? 'hr.e2e';
const HR_PASSWORD = process.env.E2E_HR_PASSWORD ?? 'sandi-e2e-panjang';
const ADMIN_USER = process.env.E2E_ADMIN_USER ?? 'admin.e2e';
const ADMIN_PASSWORD = process.env.E2E_ADMIN_PASSWORD ?? 'sandi-admin-e2e';

async function loginHr(page: Page, user = HR_USER, password = HR_PASSWORD) {
  await page.getByRole('button', { name: /Dashboard HR/i }).click();
  await expect(page.getByText('Masuk Dashboard HR')).toBeVisible();
  await page.getByLabel('Username').fill(user);
  await page.getByLabel('Kata sandi').fill(password);
  await page.getByRole('button', { name: 'Masuk' }).click();
  await expect(page.getByText('Leaderboard Hasil Evaluasi & Screening HR')).toBeVisible();
}

test.describe('Universal Candidate Screening & Ranking Platform - E2E Test Suite', () => {
  test.beforeEach(async ({ page }) => {
    // Navigate to homepage served by FastAPI
    await page.goto('/');
  });

  test('TC-01: App Header, Branding & Vacancy Selection', async ({ page }) => {
    // Check navigation brand header (strictly without legacy company markers)
    await expect(page.locator('header')).toBeVisible();
    await expect(page.getByText('CANDIDATE RANKING')).toBeVisible();
    await expect(page.getByText('CSR-ENGINE-2026')).toBeVisible();

    // Check vacancy list loaded from backend
    await expect(page.getByText('Pilihan Lowongan Kerja Aktif')).toBeVisible();
    await expect(page.getByRole('heading', { name: 'Backend Developer' })).toBeVisible();
    await expect(page.getByRole('heading', { name: 'Business Analyst' })).toBeVisible();
    await expect(page.getByRole('heading', { name: 'Junior Data Analyst' })).toBeVisible();
    await expect(page.getByRole('heading', { name: 'Management Trainee - Information Technology' })).toBeVisible();
  });

  test('TC-02: Form-First Applicant Flow with Preset CV Extraction and Submission', async ({ page }) => {
    // 1. Select Backend Developer position (click the card)
    await page.getByRole('heading', { name: 'Backend Developer' }).click();

    // Advance to Step 2: Ekstraksi CV
    const nextStepBtn = page.getByRole('button', { name: /Lanjut ke Unggah CV/i });
    await expect(nextStepBtn).toBeVisible();
    await nextStepBtn.click();

    // 2. Click Preset Sample CV for Backend Developer
    const presetButton = page.getByRole('button', { name: /Backend Developer \(Senior Golang\)/i });
    await expect(presetButton).toBeVisible();
    await presetButton.click();

    // 3. Digital Form should become active
    await expect(page.getByText(/Draf Formulir Digital Kandidat/i)).toBeVisible();
    await expect(page.getByText('Karantina Data Pribadi (Anti-Bias PII Quarantine Gate)')).toBeVisible();

    // Verify extracted values pre-filled in digital form
    const nameInput = page.locator('input[placeholder*="Rizky Pratama"]');
    await expect(nameInput).toHaveValue(/Rizky Pratama/i);

    const emailInput = page.locator('input[placeholder*="rizky@example.com"]');
    await expect(emailInput).toHaveValue(/rizky\.pratama@example\.com/i);

    const campusInput = page.locator('input[placeholder*="Universitas Indonesia / ITB"]');
    await expect(campusInput).toHaveValue(/Universitas Indonesia/i);

    // Kolom yang tidak ditemukan di CV harus kosong, bukan nilai karangan
    await expect(page.getByText(/Sebagian kolom diisi otomatis dari CV/i)).toBeVisible();

    // 4. Submit Candidate Form
    const submitBtn = page.getByRole('button', { name: /Konfirmasi & Kirim Lamaran/i });
    await expect(submitBtn).toBeEnabled();
    await submitBtn.click();

    // 5. Submission Receipt Modal
    await expect(page.getByText('Tanda Terima Pendaftaran Resmi')).toBeVisible();
    await expect(page.getByText('Lamaran Berhasil Didaftarkan')).toBeVisible();
    await expect(page.getByText('SELEKSI', { exact: true })).toBeVisible();

    // Verify PII quarantine assurance in receipt
    await expect(page.getByText(/brankas karantina PII/i)).toBeVisible();

    // 6. Navigate to HR Dashboard from Receipt Modal
    const goToHrBtn = page.getByRole('button', { name: /Buka Dashboard Leaderboard HR/i });
    await expect(goToHrBtn).toBeVisible();
    await goToHrBtn.click();

    // Dashboard HR butuh login
    await expect(page.getByText('Masuk Dashboard HR')).toBeVisible();
    await expect(page.getByText('Leaderboard Hasil Evaluasi & Screening HR')).toHaveCount(0);
  });

  test('TC-03: HR Leaderboard, Anti-Bias Privacy Audit, and Protected PII Contact Access', async ({ page }) => {
    // 1. Masuk sebagai HR
    await loginHr(page);

    // 2. Check Leaderboard Table
    await expect(page.getByText('Leaderboard Hasil Evaluasi & Screening HR')).toBeVisible();
    const table = page.locator('table');
    await expect(table).toBeVisible();

    // Verify table columns exist with actual component header labels
    await expect(page.getByRole('columnheader', { name: 'Rank' })).toBeVisible();
    await expect(page.getByRole('columnheader', { name: 'ID Pelamar (Anonim)' })).toBeVisible();
    await expect(page.getByRole('columnheader', { name: 'Visual Band' })).toBeVisible();
    await expect(page.getByRole('columnheader', { name: 'Skor Akhir (0-100)' })).toBeVisible();

    // Anti-Bias verification: No candidate personal contact info in main leaderboard table
    const tableText = await table.innerText();
    expect(tableText).not.toContain('@example.com');
    expect(tableText).not.toContain('081388776655');

    // 3. Open Dossier for first candidate using button with name 'Dossier'
    const viewDossierBtn = page.getByRole('button', { name: 'Dossier' }).first();
    await expect(viewDossierBtn).toBeVisible();
    await viewDossierBtn.click();

    // 4. Dossier Modal Verification
    await expect(page.getByText(/Dossier Penilaian Kualifikasi:/i)).toBeVisible();
    await expect(
      page.getByText(/Subskor 4 Kriteria|Skor Semua Opsi Posisi Program|Belum dinilai\./).first()
    ).toBeVisible();

    // HR mengubah status secara manual (Rule Bagian 6)
    await page.getByRole('button', { name: /^Seleksi$/ }).click();
    await page.getByRole('option', { name: 'Asesmen' }).click();
    await page.getByLabel('Catatan (opsional)').fill('Lolos seleksi berkas');
    await page.getByRole('button', { name: 'Simpan status' }).click();
    await expect(page.getByText(/Seleksi → Asesmen oleh hr\.e2e — Lolos seleksi berkas/)).toBeVisible();

    // HR dapat meminta penilaian ulang (Rule Bagian 1 poin 5)
    await page.getByRole('button', { name: 'Minta penilaian ulang' }).click();
    await expect(page.getByRole('button', { name: /^Asesmen$/ })).toBeVisible();

    // Verify Strengths (Kelebihan) section
    await expect(page.getByText(/Keunggulan & Kekuatan Utama/i)).toBeVisible();

    // 5. Protected HR Contact Access
    const unlockContactBtn = page.getByRole('button', { name: /Buka Data Kontak HR/i });
    await expect(unlockContactBtn).toBeVisible();
    await unlockContactBtn.click();

    // Verify PII is successfully revealed inside protected drawer
    await expect(page.getByText('NAMA LENGKAP PELAMAR:')).toBeVisible();
    await expect(page.getByText('WHATSAPP / NO. TELEPON:')).toBeVisible();
    await expect(page.getByText('ALAMAT EMAIL:')).toBeVisible();

    // 6. Close Modal
    const closeBtn = page.getByLabel('Tutup Dossier');
    await closeBtn.click();
    await expect(page.getByText(/Dossier Penilaian Kualifikasi:/i)).not.toBeVisible();
  });

  test('TC-04: Program vacancy scored against all options with system-assigned priorities', async ({ page }) => {
    // 1. Select Management Trainee position (program with multi-position support)
    await page.getByRole('heading', { name: 'Management Trainee - Information Technology' }).click();

    // Advance to Step 2: Ekstraksi CV
    const nextStepBtn = page.getByRole('button', { name: /Lanjut ke Unggah CV/i });
    await expect(nextStepBtn).toBeVisible();
    await nextStepBtn.click();

    // 2. Click manual form filling
    const manualBtn = page.getByRole('button', { name: /Isi Formulir Manual Tanpa CV/i });
    await expect(manualBtn).toBeVisible();
    await manualBtn.click();

    // 3. Bagian program: urutan prioritas opsional (Rule Bagian 7)
    await expect(page.getByText('7. Urutan Prioritas Posisi Program (Opsional)')).toBeVisible();

    // Fill minimum required fields
    const nameInput = page.locator('input[placeholder*="Rizky Pratama"]');
    await nameInput.fill('Alif Ihsan');

    const emailInput = page.locator('input[placeholder*="rizky@example.com"]');
    await emailInput.fill('alif.trainee@example.com');

    const phoneInput = page.locator('input[placeholder*="081234567890"]');
    await phoneInput.fill('081234567890');

    const domicileInput = page.locator('input[placeholder*="Jakarta Selatan"]');
    await domicileInput.fill('Jakarta Selatan');

    const campusInput = page.locator('input[placeholder*="Universitas Indonesia / ITB"]');
    await campusInput.fill('Institut Teknologi Bandung');

    const majorInput = page.locator('input[placeholder*="Teknik Informatika"]');
    await majorInput.fill('Teknik Informatika');

    // Formulir kosong tidak lagi berisi nilai bawaan (G-02): isi jenjang, IPK,
    // tahun lulus, keahlian, dan gaji secara eksplisit.
    await page.getByRole('button', { name: 'Pilih jenjang...' }).click();
    await page.getByRole('option', { name: /Sarjana Terapan/ }).click();
    await page.locator('input[type="number"][step="0.01"]').first().fill('3.45');
    await page.locator('input[type="number"][min="1980"]').first().fill('2024');

    const skillInput = page.locator('input[placeholder*="Ketik skill"]');
    await skillInput.fill('Python');
    await skillInput.press('Enter');

    await page.locator('input[inputmode="numeric"]').first().fill('8000000');

    // Experience section: fill or remove empty placeholder experience
    const companyInput = page.locator('input[placeholder*="PT Solusi Cloud"]');
    if (await companyInput.isVisible()) {
      await companyInput.fill('PT Nusantara Solusi');
      await page.locator('input[placeholder*="Backend Engineer"]').fill('Management Trainee Intern');
      await page.locator('textarea[placeholder*="Deskripsikan teknologi"]').fill('Membantu koordinasi pengujian integrasi sistem.');
    }

    // Submit Multi-Position Form
    const submitBtn = page.getByRole('button', { name: /Konfirmasi & Kirim Lamaran/i });
    await submitBtn.click();

    // Verify Receipt Modal appears
    await expect(page.getByText('Lamaran Berhasil Didaftarkan')).toBeVisible();
    await expect(page.getByText('SELEKSI', { exact: true })).toBeVisible();
    await expect(page.getByText(/brankas karantina PII/i)).toBeVisible();
  });

  test('TC-05: Opening from a portal vacancy link starts at CV upload', async ({ page }) => {
    await page.goto('/?vacancy=VAC-BA-02');
    await expect(page.getByText(/Business Analyst \(VAC-BA-02\)/)).toBeVisible();
    await expect(page.getByRole('button', { name: /Isi Formulir Manual Tanpa CV/i })).toBeVisible();
    await expect(page.getByRole('button', { name: /Portal Lowongan/i })).toHaveCount(0);
    await expect(page.getByRole('button', { name: 'Ubah Pilihan' })).toHaveCount(0);
  });

  test('TC-06: HR login rejects wrong password, then logs in and out', async ({ page }) => {
    await page.getByRole('button', { name: /Dashboard HR/i }).click();
    await page.getByLabel('Username').fill(HR_USER);
    await page.getByLabel('Kata sandi').fill('bukan-sandinya');
    await page.getByRole('button', { name: 'Masuk' }).click();
    await expect(page.getByRole('alert')).toContainText('Username atau kata sandi salah');

    await loginHr(page);
    await expect(page.getByRole('button', { name: 'Admin Lowongan' })).toHaveCount(0);
    await page.reload();
    await page.getByRole('button', { name: /Dashboard HR/i }).click();
    await expect(page.getByText('Leaderboard Hasil Evaluasi & Screening HR')).toBeVisible();

    await page.getByRole('button', { name: 'Keluar' }).click();
    await expect(page.getByText('Masuk Dashboard HR')).toBeVisible();
  });

  test('TC-07: Admin creates a vacancy; weights must total 100%', async ({ page }) => {
    await loginHr(page, ADMIN_USER, ADMIN_PASSWORD);
    await page.getByRole('button', { name: 'Admin Lowongan' }).click();
    await expect(page.getByRole('heading', { name: 'Admin Lowongan' })).toBeVisible();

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
    await page.getByRole('button', { name: /Portal Pelamar/i }).click();
    await page.getByRole('button', { name: /Portal Lowongan/i }).click();
    await expect(page.getByRole('heading', { name: 'QA Engineer E2E' })).toBeVisible();
  });

  test('TC-08: Master Kampus entry is suggested in the applicant form', async ({ page }) => {
    await loginHr(page, ADMIN_USER, ADMIN_PASSWORD);
    await page.getByRole('button', { name: 'Admin Lowongan' }).click();
    await page.getByRole('tab', { name: 'Master Kampus' }).click();
    await expect(page.getByRole('heading', { name: 'Master Kampus' })).toBeVisible();

    await page.getByRole('button', { name: 'Tambah kampus' }).click();
    await page.getByLabel('Nama resmi *').fill('Politeknik Uji Saran E2E');
    await page.getByLabel('Singkatan / nama lain (pisahkan dengan koma)').fill('PUSE');
    await page.getByRole('button', { name: 'Simpan' }).click();
    await expect(page.getByText('Politeknik Uji Saran E2E disimpan.')).toBeVisible();

    // Di formulir pelamar, singkatan memunculkan saran nama resmi
    await page.getByRole('button', { name: /Portal Pelamar/i }).click();
    await page.getByRole('button', { name: /Portal Lowongan/i }).click();
    await page.getByRole('button', { name: /Lanjut ke Unggah CV/i }).click();
    await page.getByRole('button', { name: /Isi Formulir Manual Tanpa CV/i }).click();
    const campus = page.locator('input[placeholder*="Universitas Indonesia / ITB"]');
    await campus.fill('puse');
    await page.getByRole('option', { name: /Politeknik Uji Saran E2E/ }).click();
    await expect(campus).toHaveValue('Politeknik Uji Saran E2E');
  });
});

