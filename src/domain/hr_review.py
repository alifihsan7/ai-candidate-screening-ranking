"""
Penilaian manual HR atas satu lamaran, dipakai untuk kalibrasi skor sistem.

Skalanya sama dengan rubrik Jev: level per dimensi 0/25/50/75/100, skor akhir 0–100,
kategori Tinggi/Sedang/Rendah. Satu penilai menyimpan satu penilaian per lamaran;
menyimpan lagi menimpa penilaiannya sendiri, bukan milik penilai lain.
"""

from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator

DIMENSION_LEVELS = (0, 25, 50, 75, 100)


class HrReviewInput(BaseModel):
    score: int = Field(..., ge=0, le=100, description="Skor akhir menurut HR, 0–100")
    category: Literal["Tinggi", "Sedang", "Rendah"] = Field(..., description="Kategori menurut HR")
    interview: bool = Field(..., description="Apakah HR akan melanjutkan kandidat ke wawancara")
    level_skills: Optional[int] = Field(default=None, description="Keahlian & kompetensi: 0/25/50/75/100")
    level_experience: Optional[int] = Field(default=None, description="Pengalaman kerja: 0/25/50/75/100")
    level_education: Optional[int] = Field(default=None, description="Pendidikan: 0/25/50/75/100")
    level_preference: Optional[int] = Field(default=None, description="Preferensi kerja: 0/25/50/75/100")
    note: Optional[str] = Field(default=None, max_length=2000, description="Alasan singkat HR")

    @field_validator("level_skills", "level_experience", "level_education", "level_preference")
    @classmethod
    def _level(cls, value: Optional[int]) -> Optional[int]:
        if value is not None and value not in DIMENSION_LEVELS:
            raise ValueError("Level harus salah satu dari 0, 25, 50, 75, 100.")
        return value

    @field_validator("note")
    @classmethod
    def _note(cls, value: Optional[str]) -> Optional[str]:
        value = (value or "").strip()
        return value or None


class HrReview(HrReviewInput):
    application_id: str
    reviewer: str = Field(..., description="Username penilai")
    reviewer_name: str = ""
    updated_at: str = Field(..., description="Waktu terakhir disimpan (ISO 8601)")
