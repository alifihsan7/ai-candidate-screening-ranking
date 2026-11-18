// Syarat sandi pelamar; sama dengan password_problems di src/applicants/routes.py
export const PASSWORD_RULES: { label: string; test: (password: string) => boolean }[] = [
  { label: 'Minimal 8 karakter', test: (p) => p.length >= 8 },
  { label: 'Ada huruf besar dan huruf kecil', test: (p) => /[a-z]/.test(p) && /[A-Z]/.test(p) },
  { label: 'Ada angka', test: (p) => /[0-9]/.test(p) },
];

export const passwordMeetsRules = (password: string) => PASSWORD_RULES.every((r) => r.test(password));

export const isValidEmail = (email: string) => /^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email.trim());
