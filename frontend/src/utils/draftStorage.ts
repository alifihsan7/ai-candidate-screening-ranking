import type { CandidateDigitalForm } from '../types';

// Draf formulir lamaran disimpan di sessionStorage supaya refresh tidak menghapus isian.
// Berisi data pribadi, jadi hanya hidup selama tab terbuka dan dihapus saat keluar atau lamaran terkirim.
const KEY = 'tig-draf-lamaran';

export interface ApplicationDraft {
  owner: string;
  vacancy_id: string;
  opened_from_portal: boolean;
  form: CandidateDigitalForm;
}

export function saveDraft(draft: ApplicationDraft): void {
  try {
    sessionStorage.setItem(KEY, JSON.stringify(draft));
  } catch {
    // Penyimpanan penuh atau diblokir: formulir tetap jalan tanpa draf.
  }
}

export function loadDraft(owner: string): ApplicationDraft | null {
  try {
    const raw = sessionStorage.getItem(KEY);
    if (!raw) return null;
    const draft = JSON.parse(raw) as ApplicationDraft;
    return draft.owner === owner && draft.form ? draft : null;
  } catch {
    return null;
  }
}

export function clearDraft(): void {
  try {
    sessionStorage.removeItem(KEY);
  } catch {
    // tidak ada yang perlu dihapus
  }
}
