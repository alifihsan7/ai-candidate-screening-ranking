"""
TIG Recruitment Screening - Anti-Bias & Privacy Quarantine Gate
Kode Referensi RFC: SPEC-TIG-2026-RECRUIT-01 (Bab 6)
Doktrin: Strict PII Quarantine, Zero Bias Leakage, Immutable Form Isolation
"""

from __future__ import annotations
from typing import Any, Dict, Tuple

from src.domain.schemas import (
    CandidateFormSubmission,
    QuarantinedPersonalInfo,
)


FORBIDDEN_PII_FIELDS = {
    "full_name",
    "phone_number",
    "email_address",
    "birth_date",
    "age",
    "gender",
    "sex",
    "religion",
    "faith",
    "social_media_links",
    "linkedin_url",
    "instagram_url",
    "twitter_handle",
    "facebook_url",
}


def sanitize_and_isolate_pii(
    raw_payload: Dict[str, Any]
) -> Tuple[QuarantinedPersonalInfo, CandidateFormSubmission]:
    """
    Memisahkan data pelamar menjadi dua struktur independen:
    1. QuarantinedPersonalInfo: Disimpan eksklusif untuk kontak HR, DILARANG dialirkan ke prompt/evaluator AI.
    2. CandidateFormSubmission: Payload kualifikasi sah yang aman dan bebas bias untuk proses penilaian AI.
    """
    app_id = str(raw_payload.get("application_id", raw_payload.get("candidate_id", "APP-ANON")))
    vac_id = str(raw_payload.get("vacancy_id", "VAC-UNSPECIFIED"))

    # 1. Karantina data pribadi sensitif
    quarantined = QuarantinedPersonalInfo(
        candidate_id=app_id,
        full_name=str(raw_payload.get("full_name", "Kandidat Teranonimasi")),
        phone_number=str(raw_payload.get("phone_number", "")),
        email_address=str(raw_payload.get("email_address", "")),
        birth_date=raw_payload.get("birth_date"),
        gender=raw_payload.get("gender"),
        religion=raw_payload.get("religion"),
        social_media_links=list(raw_payload.get("social_media_links", [])),
    )

    # 2. Rekonstruksi data kualifikasi murni (hapus semua field terlarang)
    clean_data = {k: v for k, v in raw_payload.items() if k not in FORBIDDEN_PII_FIELDS}
    clean_data["application_id"] = app_id
    clean_data["vacancy_id"] = vac_id

    # 3. Validasi ke dalam Pydantic model CandidateFormSubmission
    form_submission = CandidateFormSubmission.model_validate(clean_data)

    return quarantined, form_submission
