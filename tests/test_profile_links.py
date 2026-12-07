"""Tautan profil dan portofolio dari CV: diambil apa adanya, disimpan sebagai data pribadi, tidak dinilai."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from src.domain.schemas import QuarantinedPersonalInfo
from src.ingestion.extractor import parse_cv_text_to_draft_form
from src.ingestion.profile_links import extract_profile_links
from src.ingestion.sanitizer import sanitize_and_isolate_pii


def test_known_profile_addresses_are_taken_and_normalized():
    text = (
        "Rani Sintetis\n\n0812000011 | rani@contoh.test | https://www.linkedin.com/in/rani-sintetis/ | "
        "GITHUB.COM/RANISINTETIS\n\ngitlab.com/rani-s\n"
    )
    assert extract_profile_links(text) == [
        "https://www.linkedin.com/in/rani-sintetis",
        "https://github.com/ranisintetis",
        "https://gitlab.com/rani-s",
    ]


def test_address_split_by_line_break_or_space_is_joined():
    text = "LinkedIn :\n\nlinkedin.com/in/budi-\n\ncontoh-sintetis/\n\nGithub: https://github.com/ budisintetis\n"
    assert extract_profile_links(text) == [
        "https://linkedin.com/in/budi-contoh-sintetis",
        "https://github.com/budisintetis",
    ]


def test_hosted_personal_sites_and_labelled_links_are_taken():
    text = (
        "Email: dewi@contoh.test | Website: dewi-sintetis.my.id\n\n"
        "dewisintetis.netlify.app/ (Portfolio)\n\n"
        "PORTFOLIO\n\nhttps://karya-dewi.example-host.com/galeri\n\n"
        "[Dewi - Portfolios.pdf](https://drive.google.com/file/d/CONTOH123/view)\n"
    )
    assert extract_profile_links(text) == [
        "https://drive.google.com/file/d/CONTOH123/view",
        "https://dewi-sintetis.my.id",
        "https://dewisintetis.netlify.app",
        "https://karya-dewi.example-host.com/galeri",
    ]


def test_markdown_link_target_is_read_before_normalization():
    text = "## [https://sintetis16.github.io](https://sintetis16.github.io/)\n\n[Rani](https://www.linkedin.com/in/rani-s)"
    assert extract_profile_links(text) == ["https://sintetis16.github.io", "https://www.linkedin.com/in/rani-s"]


def test_company_pages_general_social_media_and_client_projects_are_skipped():
    text = (
        "[PT Contoh Sintetis](https://www.linkedin.com/company/pt-contoh-sintetis/)\n"
        "- [budi](https://facebook.com/budi) [budi](https://x.com/budi) [budi](https://www.youtube.com/@budi)\n"
        "- Company Profile Website : https://klien-sintetis.co.id\n"
        "- Projects (2023): toko daring. Link : Https:// toko-sintetis.com\n"
        "Tools: Git, Github, GitLab, socket.io, ASP.NET\n"
        "Kontak: budi@gmail.com\n"
        "https://github.com/\n"
    )
    assert extract_profile_links(text) == []


def test_username_without_address_is_not_turned_into_a_link():
    # G-02: "Github: budi" tidak ditulis sebagai alamat, jadi tidak dikarang menjadi tautan
    assert extract_profile_links("Linkedin: in/budi | Github: budi") == []


def test_at_most_five_links_without_duplicates():
    text = "\n".join(f"https://github.com/user{i}" for i in range(8)) + "\nhttps://github.com/user0/"
    links = extract_profile_links(text)
    assert links == [f"https://github.com/user{i}" for i in range(5)]


def test_draft_form_carries_links_as_contact_data():
    text = "Rani Sintetis\nrani@contoh.test | 081200001234 | linkedin.com/in/rani-sintetis\n\nKeahlian\nPython"
    draft = parse_cv_text_to_draft_form(text)
    assert draft["social_media_links"] == ["https://linkedin.com/in/rani-sintetis"]
    assert "social_media_links" in draft["autofilled_fields"]
    assert parse_cv_text_to_draft_form("Rani\nKeahlian\nPython")["social_media_links"] == []


def _pii(links):
    return QuarantinedPersonalInfo(candidate_id="A", full_name="R", phone_number="", email_address="", social_media_links=links)


def test_links_are_validated_on_the_server():
    assert _pii(["github.com/rani", " ", "https://github.com/rani"]).social_media_links == ["https://github.com/rani"]
    for bad in (["bukan tautan"], ["javascript:alert(1)"], ["https://contoh"], ["https://a.id/" + "x" * 300]):
        with pytest.raises(ValidationError):
            _pii(bad)
    with pytest.raises(ValidationError):
        _pii([f"https://github.com/u{i}" for i in range(6)])


def test_links_stay_in_quarantine_and_out_of_the_scored_form():
    draft = parse_cv_text_to_draft_form(
        "Rani Sintetis\nrani@contoh.test | 081200001234 | https://github.com/ranisintetis\n\n"
        "Pendidikan\nUniversitas Contoh, S1 Informatika, IPK 3.5, 2022\n\nKeahlian\nPython"
    )
    draft["educations"][0].update({"institution_name": "Universitas Contoh", "degree_level": "D4/S1", "major": "Informatika"})
    draft["preference"].update({"expected_salary": 8_000_000, "current_domicile": "Bandung"})
    pii, clean = sanitize_and_isolate_pii(draft)
    assert pii.social_media_links == ["https://github.com/ranisintetis"]
    assert "ranisintetis" not in clean.model_dump_json()
