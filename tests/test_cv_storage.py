"""Penyimpanan berkas CV: unggah, tautan ke lamaran, unduhan Recruiter, dan formulir milik pelamar sendiri."""

from __future__ import annotations

import pymupdf
from starlette.testclient import TestClient

from auth_helpers import login_as_applicant, login_as_hr
from src.api.main import app

CV_LINES = [
    "Rani Sintetis",
    "rani.sintetis@contoh.test | 081200001234 | Bandung",
    "",
    "Pendidikan",
    "Universitas Contoh Sintetis",
    "Sarjana Teknik Informatika, IPK 3,55, lulus 2022",
    "",
    "Keahlian",
    "Python, FastAPI, PostgreSQL, Docker",
]


def _pdf() -> bytes:
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), "\n".join(CV_LINES), fontsize=11)
    data = doc.tobytes()
    doc.close()
    return data


def _form(draft: dict) -> dict:
    form = {k: v for k, v in draft.items() if k != "autofill_notes"}
    form["vacancy_id"] = "VAC-BE-01"
    form["preference"] = {"expected_salary": 8_000_000, "current_domicile": "Bandung", "willing_to_relocate": True}
    form["educations"] = [
        {"institution_name": "Universitas Contoh Sintetis", "degree_level": "D4/S1", "major": "Informatika", "gpa": 3.55, "graduation_year": 2022}
    ]
    form["skills"] = ["Python", "FastAPI"]
    return form


def _applicant_client() -> TestClient:
    c = TestClient(app)
    login_as_applicant(c)
    return c


def _hr_client() -> TestClient:
    c = TestClient(app)
    login_as_hr(c)
    return c


def _upload(c: TestClient, content: bytes, name: str = "cv-rani.pdf"):
    return c.post("/api/v1/extract-draft?vacancy_id=VAC-BE-01", files={"file": (name, content, "application/pdf")})


def test_uploaded_cv_is_kept_and_linked_when_the_form_is_sent():
    applicant, hr = _applicant_client(), _hr_client()
    content = _pdf()
    res = _upload(applicant, content)
    assert res.status_code == 200, res.text
    draft = res.json()["draft_form"]
    assert draft["cv_token"]

    sent = applicant.post("/api/v1/candidates/submit", json=_form(draft))
    assert sent.status_code == 200, sent.text
    app_id = sent.json()["application_id"]

    mine = applicant.get(f"/api/v1/applicant/applications/{app_id}/cv")
    assert mine.status_code == 200
    assert mine.content == content
    assert mine.headers["content-type"] == "application/pdf"
    assert "attachment" in mine.headers["content-disposition"]
    assert mine.headers["x-content-type-options"] == "nosniff"

    recruiter = hr.get(f"/api/v1/dossiers/{app_id}/cv")
    assert recruiter.status_code == 200 and recruiter.content == content
    assert hr.get(f"/api/v1/dossiers/{app_id}/form").json()["cv"]["filename"] == "cv-rani.pdf"


def test_applicant_sees_own_form_read_only_without_scores():
    applicant = _applicant_client()
    draft = _upload(applicant, _pdf()).json()["draft_form"]
    app_id = applicant.post("/api/v1/candidates/submit", json=_form(draft)).json()["application_id"]
    view = applicant.get(f"/api/v1/applicant/applications/{app_id}/form")
    assert view.status_code == 200
    body = view.json()
    assert body["skills"] == ["Python", "FastAPI"]
    assert body["contact"]["email_address"] == "rani.sintetis@contoh.test"
    assert body["cv"]["filename"] == "cv-rani.pdf"
    assert not {"final_score", "visual_band", "summary", "strengths"} & set(body)


def test_other_applicant_cannot_read_the_cv_or_form_and_anonymous_is_rejected():
    owner, other = _applicant_client(), _applicant_client()
    draft = _upload(owner, _pdf()).json()["draft_form"]
    app_id = owner.post("/api/v1/candidates/submit", json=_form(draft)).json()["application_id"]
    assert other.get(f"/api/v1/applicant/applications/{app_id}/cv").status_code == 404
    assert other.get(f"/api/v1/applicant/applications/{app_id}/form").status_code == 404
    assert TestClient(app).get(f"/api/v1/applicant/applications/{app_id}/cv").status_code == 401
    assert TestClient(app).get(f"/api/v1/dossiers/{app_id}/cv").status_code in (401, 403)


def test_token_of_another_applicant_or_reused_token_does_not_attach():
    owner, thief = _applicant_client(), _applicant_client()
    draft = _upload(owner, _pdf()).json()["draft_form"]
    stolen = thief.post("/api/v1/candidates/submit", json=_form(draft)).json()["application_id"]
    assert thief.get(f"/api/v1/applicant/applications/{stolen}/cv").status_code == 404
    first = owner.post("/api/v1/candidates/submit", json=_form(draft)).json()["application_id"]
    again = owner.post("/api/v1/candidates/submit", json=_form(draft)).json()["application_id"]
    assert owner.get(f"/api/v1/applicant/applications/{first}/cv").status_code == 200
    assert owner.get(f"/api/v1/applicant/applications/{again}/cv").status_code == 404


def test_application_without_uploaded_cv_has_no_cv_and_oversized_upload_is_rejected():
    applicant, hr = _applicant_client(), _hr_client()
    draft = applicant.post("/api/v1/extract-draft-text", json={"raw_text": "\n".join(CV_LINES), "vacancy_id": "VAC-BE-01"}).json()["draft_form"]
    assert "cv_token" not in draft
    app_id = applicant.post("/api/v1/candidates/submit", json=_form(draft)).json()["application_id"]
    assert hr.get(f"/api/v1/dossiers/{app_id}/cv").status_code == 404
    assert hr.get(f"/api/v1/dossiers/{app_id}/form").json()["cv"] is None
    big = _upload(applicant, b"%PDF-" + b"0" * (10 * 1024 * 1024 + 1))
    assert big.status_code == 413


def test_recruiter_can_view_pdf_inline_sandboxed_and_read_cv_info():
    applicant, hr = _applicant_client(), _hr_client()
    content = _pdf()
    draft = _upload(applicant, content).json()["draft_form"]
    app_id = applicant.post("/api/v1/candidates/submit", json=_form(draft)).json()["application_id"]

    view = hr.get(f"/api/v1/dossiers/{app_id}/cv?inline=true")
    assert view.status_code == 200 and view.content == content
    assert view.headers["content-disposition"].startswith("inline")
    assert view.headers["content-security-policy"] == "sandbox"

    info = hr.get(f"/api/v1/dossiers/{app_id}/cv-info")
    assert info.status_code == 200
    assert info.json()["filename"] == "cv-rani.pdf"
    assert info.json()["content_type"] == "application/pdf"
    assert TestClient(app).get(f"/api/v1/dossiers/{app_id}/cv-info").status_code in (401, 403)

    mine = applicant.get(f"/api/v1/applicant/applications/{app_id}/cv?inline=true")
    assert mine.headers["content-disposition"].startswith("inline")


def test_docx_cv_is_always_downloaded_even_when_viewing_is_requested():
    from src.applicants.routes import cv_download_response

    res = cv_download_response(("cv.docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document", b"PK"), inline=True)
    assert res.headers["content-disposition"].startswith("attachment")
    assert "content-security-policy" not in res.headers


def test_cv_info_is_null_when_no_cv_was_kept():
    hr = _hr_client()
    assert hr.get("/api/v1/dossiers/TIDAK-ADA/cv-info").json() is None


def test_profile_links_reach_the_recruiter_and_the_applicant_but_bad_links_are_rejected():
    applicant, hr = _applicant_client(), _hr_client()
    draft = _upload(applicant, _pdf()).json()["draft_form"]
    form = _form(draft) | {"social_media_links": ["linkedin.com/in/rani-sintetis", ""]}
    app_id = applicant.post("/api/v1/candidates/submit", json=form).json()["application_id"]
    assert hr.get(f"/api/v1/dossiers/{app_id}/form").json()["contact"]["social_media_links"] == [
        "https://linkedin.com/in/rani-sintetis"
    ]
    own = applicant.get(f"/api/v1/applicant/applications/{app_id}/form").json()
    assert own["contact"]["social_media_links"] == ["https://linkedin.com/in/rani-sintetis"]
    assert "social_media_links" not in own

    bad = applicant.post("/api/v1/candidates/submit", json=_form(draft) | {"social_media_links": ["bukan tautan"]})
    assert bad.status_code == 422
