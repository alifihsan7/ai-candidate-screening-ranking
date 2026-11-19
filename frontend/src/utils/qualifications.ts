// Kualifikasi lowongan disimpan sebagai satu daftar; bagiannya dibedakan lewat awalan
// ("Tanggung jawab:" dan "Nilai tambah:"). Aturan awalan sama dengan di server (src/domain/schemas.py).
const DUTY_PREFIX = /^\s*tanggung\s+jawab\s*[:\-–—]\s*/i;
const BONUS_PREFIX = /^\s*nilai\s+tambah\s*[:\-–—]\s*/i;

export interface QualificationSections {
  duties: string[];
  main: string[];
  bonus: string[];
}

export function splitQualifications(items: string[] = []): QualificationSections {
  const out: QualificationSections = { duties: [], main: [], bonus: [] };
  for (const item of items) {
    if (DUTY_PREFIX.test(item)) out.duties.push(item.replace(DUTY_PREFIX, '').trim());
    else if (BONUS_PREFIX.test(item)) out.bonus.push(item.replace(BONUS_PREFIX, '').trim());
    else out.main.push(item);
  }
  return out;
}

export function joinQualifications({ duties, main, bonus }: QualificationSections): string[] {
  return [
    ...duties.map((t) => `Tanggung jawab: ${t}`),
    ...main,
    ...bonus.map((t) => `Nilai tambah: ${t}`),
  ];
}
