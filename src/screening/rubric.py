"""
Rubrik versi 1 untuk penilaian hybrid (PRD Bagian 8.1 dan 8.2).

Instruksi dan rubrik hanya berasal dari kode dan konfigurasi lowongan. Teks
kandidat tidak pernah dimasukkan ke sini; teks itu hanya ada di `state` (S-09).
Setiap perubahan isi rubrik wajib menaikkan `RUBRIC_VERSION` (N-04).
"""

from __future__ import annotations

from typing import Dict

from typesafe_sdk import Choice, Question, Score, ScoreAnswer

from src.domain.schemas import JobPositionRequirement

RUBRIC_VERSION = "hybrid-v1"

EVIDENCE_LEVELS = [
    "Tidak disebut sama sekali di formulir.",
    "Hanya disebut di daftar keahlian, tanpa bukti pemakaian.",
    "Dipakai dalam setidaknya satu pengalaman kerja atau proyek.",
    "Menjadi keahlian utama di beberapa pengalaman, dengan hasil yang diuraikan.",
]

RELEVANCE_LEVELS = [
    "Tidak relevan dengan posisi.",
    "Sedikit relevan: bidang berbeda, sebagian kecil tugas terkait.",
    "Cukup relevan: bidang terkait, sebagian besar tugas sejenis.",
    "Sangat relevan: bidang dan tugas sama dengan posisi.",
]

SCOPE_LEVELS = [
    "Tugas pelaksana dengan arahan rinci.",
    "Mengerjakan tugas mandiri dalam lingkup kecil.",
    "Bertanggung jawab atas satu bagian sistem atau proses.",
    "Memimpin pekerjaan lintas tim atau lingkup menengah.",
    "Memimpin lingkup besar dengan hasil terukur.",
]

MAJOR_LABELS = {
    "sama": "Jurusan sama dengan salah satu jurusan yang direkomendasikan.",
    "serumpun": "Jurusan satu rumpun keilmuan dengan jurusan yang direkomendasikan.",
    "terkait": "Jurusan berbeda rumpun tetapi sebagian materinya terkait.",
    "tidak_terkait": "Jurusan tidak terkait.",
}

POTENTIAL_LEVELS = [
    "Tidak ada bukti dari proyek, magang, atau prestasi.",
    "Ada sedikit bukti, belum terkait posisi.",
    "Ada bukti yang terkait posisi.",
    "Bukti kuat dan berulang yang terkait posisi.",
]


def build_hybrid_questions(
    requirement: JobPositionRequirement,
    *,
    experience_count: int,
    fresh_graduate_path: bool = False,
) -> Dict[str, Question]:
    """Menyusun pertanyaan semantik untuk satu pasangan kandidat–posisi.

    `experience_count` dan `fresh_graduate_path` dihitung kode dari formulir;
    keduanya hanya menentukan jumlah dan jenis pertanyaan, bukan isinya.
    """
    position = requirement.position_title
    questions: Dict[str, Question] = {}

    for i, competency in enumerate(requirement.key_competencies):
        questions[f"kompetensi_{i}"] = Score(
            instructions=f"Seberapa kuat bukti kandidat menguasai kompetensi: {competency}?",
            criteria=EVIDENCE_LEVELS,
        )
    for i, qualification in enumerate(requirement.key_qualifications):
        questions[f"kualifikasi_{i}"] = Score(
            instructions=f"Seberapa kuat bukti kandidat memenuhi kualifikasi: {qualification}?",
            criteria=EVIDENCE_LEVELS,
        )

    if requirement.recommended_majors:
        questions["jurusan"] = Choice(
            instructions=(
                "Hubungan jurusan pada pendidikan tertinggi kandidat dengan jurusan yang "
                f"direkomendasikan: {', '.join(requirement.recommended_majors)}."
            ),
            criteria=MAJOR_LABELS,
        )

    if fresh_graduate_path:
        questions["proyek_relevan"] = Score(
            instructions=f"Seberapa relevan proyek kandidat dengan kompetensi posisi {position}?",
            criteria=RELEVANCE_LEVELS,
        )
        questions["potensi"] = Score(
            instructions="Seberapa kuat bukti potensi kandidat dari proyek, magang, dan prestasi?",
            criteria=POTENTIAL_LEVELS,
        )
        questions["organisasi"] = Score(
            instructions="Seberapa besar peran dan tanggung jawab kandidat di organisasi atau kepanitiaan?",
            criteria=POTENTIAL_LEVELS,
        )
    else:
        for j in range(experience_count):
            questions[f"relevansi_pengalaman_{j}"] = Score(
                instructions=(
                    f"Seberapa relevan pengalaman ke-{j + 1} di daftar 'pengalaman' "
                    f"dengan posisi {position}?"
                ),
                criteria=RELEVANCE_LEVELS,
            )
        if experience_count:
            questions["relevansi_bidang"] = Score(
                instructions=f"Seberapa relevan keseluruhan riwayat kerja kandidat dengan posisi {position}?",
                criteria=RELEVANCE_LEVELS,
            )
            questions["lingkup"] = Score(
                instructions="Seberapa besar lingkup dan kedalaman tanggung jawab kandidat di riwayat kerjanya?",
                criteria=SCOPE_LEVELS,
            )

    return questions


def normalized_score(answer: ScoreAnswer) -> float:
    """Mengubah nilai harapan `score` (0..level tertinggi) menjadi 0–100."""
    top_level = max(answer.legend) if answer.legend else 0
    if top_level <= 0:
        return 0.0
    return max(0.0, min(100.0, answer.score / top_level * 100.0))
