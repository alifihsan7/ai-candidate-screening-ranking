"""Uji skala Jev dengan profil sintetis; tidak membaca CV atau database.

Default hanya menyiapkan kasus. --live mengirim profil sintetis ke TypeSafe.
Bandingkan 10 label lama dengan 5 label baru, seluruh instruksi lain sama.
Hasil ini mengukur sensitivitas skala, bukan akurasi seleksi kandidat.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
from pathlib import Path
import statistics
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.domain.schemas import CandidateFormSubmission, JobPositionRequirement
from src.screening.jev_client import JevClient
from src.screening.pii_gate import build_jev_state
from src.screening.rubric import RUBRIC_VERSION, build_single_questions, normalized

LEGACY_LEVELS = [
    "Sama sekali tidak cocok.", "Sangat sedikit cocok.", "Sedikit cocok.",
    "Kurang cocok.", "Agak cocok.", "Cukup cocok.", "Cocok.",
    "Sangat cocok.", "Hampir sepenuhnya cocok.", "Sepenuhnya cocok.",
]


def cases():
    requirement = JobPositionRequirement(
        vacancy_id="SYNTHETIC-SCALE", position_title="Backend Engineer (Associate)",
        required_experience_months=24, recommended_majors=["Teknik Informatika"],
        key_competencies=["Pengembangan API REST", "Bahasa pemrograman backend", "SQL",
                          "Pengujian otomatis", "Git dan code review"],
        key_qualifications=["Membangun dan memelihara backend", "Nilai tambah: Docker"],
        work_location="Jakarta", work_model="HYBRID",
        salary_bracket_min=9_000_000, salary_bracket_max=15_000_000,
    )
    profiles = [
        ("backend", ["PHP", "Laravel", "MySQL"], 36,
         "Membangun API integrasi sistem, otorisasi pengguna, dan basis data MySQL."),
        ("backend_testing", ["Python", "SQL", "Git", "Pytest", "Docker"], 36,
         "Membangun REST API, optimasi SQL, unit dan integration test, code review dengan Git, deployment Docker."),
        ("unrelated", ["Microsoft Excel"], 36, "Menyusun laporan inventaris dan mengelola dokumen administrasi."),
    ]
    for label, skills, months, description in profiles:
        submission = CandidateFormSubmission(
            application_id=f"SYNTHETIC-{label}", vacancy_id=requirement.vacancy_id,
            educations=[dict(institution_name="Universitas Contoh", degree_level="D4/S1",
                             major="Teknik Informatika", gpa=3.0, graduation_year=2021)],
            experiences=[dict(company_name="Perusahaan Contoh", job_title=label,
                              duration_months=months, job_scope_description=description)],
            skills=skills,
            preference=dict(expected_salary=8_000_000, current_domicile="Bandung", willing_to_relocate=True),
        )
        yield label, requirement, submission


async def evaluate(repeats: int, output: Path):
    # Membaca rahasia tanpa mencetak atau mengubah berkas konfigurasi.
    from dotenv import load_dotenv

    load_dotenv(ROOT / ".env", override=False)
    if not os.environ.get("TYPESAFE_API_KEY"):
        raise SystemExit("TYPESAFE_API_KEY belum tersedia")
    client = JevClient.from_env()
    result = {"rubric_version": RUBRIC_VERSION, "synthetic_only": True,
              "comparison": "Hanya label skala keseluruhan berbeda; instruksi memakai rubrik saat ini.",
              "rows": []}
    output.parent.mkdir(parents=True, exist_ok=True)
    try:
        for label, requirement, submission in cases():
            for repeat in range(repeats):
                # Balik urutan setiap pengulangan untuk mengurangi efek urutan panggilan.
                variants = ["legacy_10", "current_5"]
                if repeat % 2:
                    variants.reverse()
                for variant in variants:
                    questions = build_single_questions(requirement)
                    if variant == "legacy_10":
                        questions["skor_akhir"] = questions["skor_akhir"].model_copy(update={"criteria": LEGACY_LEVELS})
                    response = await client.ask(build_jev_state(submission), questions)
                    scores = {key: round(normalized(answer.model_dump(mode="json")), 2)
                              for key, answer in response.answers.items()
                              if key.startswith("skor_")}
                    result["rows"].append(dict(profile=label, repeat=repeat + 1, variant=variant,
                                               model=response.model, scores=scores,
                                               input_tokens=response.usage.input_tokens,
                                               output_tokens=response.usage.output_tokens))
                    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
                    print(label, repeat + 1, variant, scores.get("skor_akhir"), flush=True)
    finally:
        await client.aclose()
    result["mean_final_scores"] = {
        label: {variant: round(statistics.mean(r["scores"]["skor_akhir"] for r in result["rows"]
                                              if r["profile"] == label and r["variant"] == variant), 2)
                for variant in ("legacy_10", "current_5")}
        for label, _, _ in cases()
    }
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--repeats", type=int, default=2, choices=range(1, 6))
    parser.add_argument("--output", type=Path, default=ROOT / "data/rubric_scale_synthetic.json")
    args = parser.parse_args()
    if args.live:
        asyncio.run(evaluate(args.repeats, args.output))
    else:
        print("Profil sintetis siap:", ", ".join(label for label, _, _ in cases()))
        print("IPK 3,00; gaji Rp8 juta. Gunakan --live untuk mengirim ke Jev.")
