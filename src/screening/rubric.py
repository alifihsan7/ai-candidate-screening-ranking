"""
Pertanyaan Jev sesuai Rule Screening CV - TIG.

- Lowongan reguler (Bagian 2-4): satu permintaan berisi empat subskor, skor
  akhir yang ditentukan model dengan bobot sebagai pedoman, pencocokan tier
  kampus bila HR mengisi daftar tier, dan penilaian per kompetensi/kualifikasi
  sebagai dasar kelebihan dan kekurangan.
- Lowongan program (Bagian 7): satu permintaan per opsi posisi, memakai
  ringkasan persyaratan (pendidikan, IPK, kompetensi kunci, kualifikasi,
  jurusan) tanpa bobot kriteria. Setelah opsi utama ditentukan, satu
  permintaan lagi meminta empat subskor opsi itu (Bagian 1) sebagai rincian
  untuk HR; skor utama tidak berubah.

Instruksi hanya berisi persyaratan dari konfigurasi lowongan; data kandidat
hanya ada di `state`. Setiap perubahan isi pertanyaan wajib menaikkan
`RUBRIC_VERSION`.
"""

from __future__ import annotations

from typing import Any, Dict, Mapping

from src.domain.schemas import JobPositionRequirement, bonus_text, is_duty, scored_qualifications

from typesafe_sdk import Choice, Noul, Question, Score

RUBRIC_VERSION = "rule-v8"

# Kualifikasi berawalan "Nilai tambah:" adalah bonus, bukan syarat wajib
BONUS_NOTE = (
    " Kualifikasi berawalan \"Nilai tambah:\" adalah bonus: bila terpenuhi boleh menaikkan penilaian,"
    " tetapi bila tidak terpenuhi jangan menurunkannya."
)

# Batas API TypeSafe: pertanyaan `score` paling banyak 10 level
# (422 "List should have at most 10 items" pada rule-v1 dengan 11 level).
MAX_SCORE_LEVELS = 10

DIMENSION_LEVELS = [
    "Tidak sesuai dengan persyaratan.",
    "Sedikit sesuai dengan persyaratan.",
    "Sebagian sesuai dengan persyaratan.",
    "Sebagian besar sesuai dengan persyaratan.",
    "Sesuai penuh atau melebihi persyaratan.",
]

# Skala semantik sama untuk skor keseluruhan dan rincian. Skor tetap jawaban AI.
OVERALL_LEVELS = list(DIMENSION_LEVELS)

DIMENSIONS = {
    "skor_keahlian": "Keahlian & Kompetensi",
    "skor_pengalaman": "Pengalaman Kerja",
    "skor_pendidikan": "Pendidikan & IPK",
    "skor_preferensi": "Preferensi & Kondisi Kerja",
}

TIER_LABELS = {
    "tier_1": "tier_1_institutions",
    "tier_2": "tier_2_institutions",
    "tier_3": "tier_3_institutions",
}

PROGRAM_FACTORS = {
    "pendidikan": "Jenjang pendidikan",
    "ipk": "IPK",
    "kompetensi_kunci": "Kompetensi kunci",
    "kualifikasi": "Kualifikasi",
    "jurusan": "Jurusan",
}


def campus_tier_applies(requirement: JobPositionRequirement) -> bool:
    """Rule Bagian 4: tier kampus hanya dinilai pada lowongan reguler yang daftar tiernya diisi."""
    return not requirement.is_program_vacancy and not requirement.campus_tiers.is_empty()


def _requirements(requirement: JobPositionRequirement) -> Dict[str, Any]:
    return {
        "posisi": requirement.position_title,
        "pendidikan_minimum": requirement.required_education_level.value,
        "ipk_minimum": requirement.minimum_gpa,
        "jurusan_direkomendasikan": requirement.recommended_majors,
        "pengalaman_dibutuhkan_bulan": requirement.required_experience_months,
        "kompetensi_kunci": requirement.key_competencies,
        "kualifikasi": scored_qualifications(requirement.key_qualifications),
        "lokasi": requirement.work_location,
        "model_kerja": requirement.work_model.value,
        "rentang_gaji": [requirement.salary_bracket_min, requirement.salary_bracket_max],
    }


def _tier_lists(requirement: JobPositionRequirement) -> Dict[str, list]:
    tiers = requirement.campus_tiers
    return {label: getattr(tiers, attr) for label, attr in TIER_LABELS.items() if getattr(tiers, attr)}


def _dimension_questions(requirement: JobPositionRequirement, *, with_tier: bool) -> Dict[str, Question]:
    """Empat pertanyaan subskor (Rule Bagian 1), dipakai lowongan reguler dan rincian opsi utama program."""
    req = _requirements(requirement)

    education_question = (
        "Bandingkan jenjang dan IPK kandidat dengan syarat minimum, dan nilai relevansi jurusannya."
        " Bila sebuah riwayat pendidikan tidak punya IPK (jenjang SMA/SMK), jangan dihitung sebagai kekurangan;"
        " nilai dari jenjang dan jurusannya saja."
    )
    education_context: Dict[str, Any] = {
        "pendidikan_minimum": req["pendidikan_minimum"],
        "ipk_minimum": req["ipk_minimum"],
        "jurusan_direkomendasikan": req["jurusan_direkomendasikan"],
    }
    if with_tier:
        education_question += (
            " Nilai juga tier kampus: cocokkan nama atau singkatan kampus kandidat dengan daftar tier."
            " Tier 1 mendapat nilai tertinggi untuk komponen kampus, disusul Tier 2, lalu Tier 3."
            " Kampus di luar daftar mendapat nilai dasar, tetapi kandidat tetap dinilai adil"
            " berdasarkan jenjang dan IPK."
        )
        education_context["daftar_tier_kampus"] = _tier_lists(requirement)

    return {
        "skor_keahlian": Score(
            instructions={
                "pertanyaan": (
                    "Seberapa sesuai keahlian dan kemampuan bahasa kandidat (termasuk sertifikat seperti"
                    " TOEFL/IELTS/TOEIC) dengan kualifikasi dan kompetensi kunci posisi?"
                    + BONUS_NOTE
                ),
                "posisi": req["posisi"],
                "kompetensi_kunci": req["kompetensi_kunci"],
                "kualifikasi": req["kualifikasi"],
            },
            criteria=DIMENSION_LEVELS,
        ),
        "skor_pengalaman": Score(
            instructions={
                "pertanyaan": (
                    "Nilai relevansi bidang, lingkup, durasi, dan kedalaman pengalaman kerja kandidat"
                    " terhadap posisi. Untuk fresh graduate pada posisi junior, yang dinilai adalah"
                    " potensi dan proyek yang relevan. Kandidat adalah fresh graduate bila `lulusan_baru`"
                    " bernilai true."
                ),
                "posisi": req["posisi"],
                "pengalaman_dibutuhkan_bulan": req["pengalaman_dibutuhkan_bulan"],
                "kompetensi_kunci": req["kompetensi_kunci"],
                "kualifikasi": req["kualifikasi"],
                "catatan_bonus": BONUS_NOTE.strip(),
            },
            criteria=DIMENSION_LEVELS,
        ),
        "skor_pendidikan": Score(
            instructions={"pertanyaan": education_question, **education_context},
            criteria=DIMENSION_LEVELS,
        ),
        "skor_preferensi": Score(
            instructions={
                "pertanyaan": (
                    "Seberapa sesuai gaji yang diharapkan kandidat dengan rentang gaji, domisilinya"
                    " terhadap lokasi dan model kerja, serta kesiapannya ditempatkan?"
                ),
                "lokasi": req["lokasi"],
                "model_kerja": req["model_kerja"],
                "rentang_gaji": req["rentang_gaji"],
            },
            criteria=DIMENSION_LEVELS,
        ),
    }


def build_single_questions(requirement: JobPositionRequirement) -> Dict[str, Question]:
    req = _requirements(requirement)
    weights = requirement.weights
    with_tier = campus_tier_applies(requirement)

    questions: Dict[str, Question] = {
        **_dimension_questions(requirement, with_tier=with_tier),
        "skor_akhir": Score(
            instructions={
                "pertanyaan": (
                    "Seberapa cocok kandidat dengan posisi ini secara keseluruhan? Pertimbangkan"
                    " keempat kriteria dengan bobot berikut sebagai pedoman. Persyaratan adalah bahan"
                    " pertimbangan, bukan syarat gugur."
                    " Untuk fresh graduate pada posisi junior, nilai potensi dan proyek yang relevan."
                    " Kandidat adalah fresh graduate bila `lulusan_baru` bernilai true."
                    + BONUS_NOTE
                ),
                "bobot_kriteria_persen": {
                    DIMENSIONS["skor_keahlian"]: round(weights.weight_skills * 100),
                    DIMENSIONS["skor_pengalaman"]: round(weights.weight_experience * 100),
                    DIMENSIONS["skor_pendidikan"]: round(weights.weight_education * 100),
                    DIMENSIONS["skor_preferensi"]: round(weights.weight_preference * 100),
                },
                "persyaratan": {**req, **({"daftar_tier_kampus": _tier_lists(requirement)} if with_tier else {})},
            },
            criteria=OVERALL_LEVELS,
        ),
    }

    if with_tier:
        tier_criteria: Dict[str, Any] = {
            label: {"keterangan": f"Kampus kandidat termasuk {label.replace('_', ' ').title()}.", "kampus": names}
            for label, names in _tier_lists(requirement).items()
        }
        tier_criteria["di_luar_daftar"] = "Kampus kandidat tidak ada di daftar tier mana pun."
        questions["tier_kampus"] = Choice(
            instructions="Di tier mana kampus pada pendidikan tertinggi kandidat? Perhatikan singkatan nama kampus.",
            criteria=tier_criteria,
        )

    for i, competency in enumerate(requirement.key_competencies):
        questions[f"kompetensi_{i}"] = Noul(instructions=f"Apakah kandidat menguasai kompetensi kunci: {competency}?")
    for i, qualification in enumerate(requirement.key_qualifications):
        if is_duty(qualification):
            continue  # nomor i tetap mengikuti urutan di lowongan
        bonus = bonus_text(qualification)
        if bonus is not None:
            instructions = f"Apakah kandidat memiliki nilai tambah berikut? Ini bonus, bukan syarat wajib: {bonus}?"
        else:
            instructions = f"Apakah kandidat memenuhi kualifikasi: {qualification}?"
        questions[f"kualifikasi_{i}"] = Noul(instructions=instructions)

    return questions


def build_program_option_questions(requirement: JobPositionRequirement) -> Dict[str, Question]:
    """Rule Bagian 7: ringkasan persyaratan per opsi posisi, tanpa bobot kriteria."""
    summary = {
        "posisi": requirement.position_title,
        "pendidikan_minimum": requirement.required_education_level.value,
        "ipk_minimum": requirement.minimum_gpa,
        "kompetensi_kunci": requirement.key_competencies,
        "kualifikasi": scored_qualifications(requirement.key_qualifications),
        "jurusan_direkomendasikan": requirement.recommended_majors,
    }
    return {
        "skor_posisi": Score(
            instructions={
                "pertanyaan": "Seberapa cocok kandidat dengan posisi ini berdasarkan ringkasan persyaratan berikut?" + BONUS_NOTE,
                "ringkasan_persyaratan": summary,
            },
            criteria=OVERALL_LEVELS,
        ),
        "faktor_terkuat": Choice(
            instructions={
                "pertanyaan": "Bagian ringkasan persyaratan mana yang paling sesuai dengan kandidat?",
                "ringkasan_persyaratan": summary,
            },
            criteria={key: label for key, label in PROGRAM_FACTORS.items()},
        ),
        "faktor_terlemah": Choice(
            instructions={
                "pertanyaan": "Bagian ringkasan persyaratan mana yang paling kurang sesuai dengan kandidat?",
                "ringkasan_persyaratan": summary,
            },
            criteria={key: label for key, label in PROGRAM_FACTORS.items()},
        ),
    }


def build_program_detail_questions(requirement: JobPositionRequirement) -> Dict[str, Question]:
    """Rincian 4 subskor untuk opsi utama lowongan program.

    Hanya informasi untuk HR: skor utama tetap dari `build_program_option_questions`
    (Rule Bagian 7), jadi bobot kriteria dan tier kampus tidak dipakai di sini.
    """
    return _dimension_questions(requirement, with_tier=False)


def normalized(answer: Mapping[str, Any]) -> float:
    """Mengubah jawaban `score` (dict dari catatan penilaian) menjadi 0-100."""
    levels = [int(k) for k in answer.get("legend", {})]
    top = max(levels) if levels else 0
    if top <= 0:
        return 0.0
    return max(0.0, min(100.0, float(answer["score"]) / top * 100.0))
