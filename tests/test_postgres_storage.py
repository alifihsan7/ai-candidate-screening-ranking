"""
Uji penyimpanan PostgreSQL. Berjalan hanya bila TEST_DATABASE_URL diisi, misalnya:

    TEST_DATABASE_URL=postgresql:///candidate_screening_test pytest tests/test_postgres_storage.py

Database uji dikosongkan di awal setiap uji. Jangan arahkan ke database produksi.
"""

from __future__ import annotations

import os
from datetime import datetime, timezone

import pytest

TEST_URL = os.environ.get("TEST_DATABASE_URL", "")

pytestmark = pytest.mark.skipif(not TEST_URL, reason="TEST_DATABASE_URL tidak diisi")

from psycopg_pool import ConnectionPool

from src.domain.schemas import (
    CandidateScoreDossier,
    QuarantinedPersonalInfo,
    RecruitmentStage,
    VisualScoreBand,
)
from src.ingestion.sanitizer import sanitize_and_isolate_pii
from src.screening.assessment_log import AssessmentRecord
from src.storage import postgres
from src.storage.repository import default_vacancies

KEY = "kunci-uji-bukan-rahasia"


@pytest.fixture()
def pool():
    assert "test" in TEST_URL, "TEST_DATABASE_URL harus menunjuk database uji"
    with ConnectionPool(TEST_URL, min_size=1, max_size=2, open=True) as p:
        with p.connection() as conn:
            conn.execute("DROP SCHEMA public CASCADE; CREATE SCHEMA public;")
        postgres.migrate(p)
        yield p


def _dossier(app_id: str, score, stage=RecruitmentStage.SELEKSI):
    return CandidateScoreDossier(
        application_id=app_id,
        vacancy_id="VAC-BE-01",
        final_score=score,
        visual_band=CandidateScoreDossier.compute_visual_band(score),
        evaluation_stage=stage,
    )


def test_migrations_are_idempotent(pool):
    postgres.migrate(pool)
    with pool.connection() as conn:
        assert conn.execute("SELECT count(*) FROM schema_migrations").fetchone()[0] == len(postgres.MIGRATIONS)


def test_vacancies_round_trip_and_program_order(pool):
    repo = postgres.PostgresVacancyRepository(pool)
    for order, vacancy in enumerate(default_vacancies()):
        repo.save(vacancy, sort_order=order)
    assert [v.vacancy_id for v in repo.list_all()] == [v.vacancy_id for v in default_vacancies()]
    assert [v.vacancy_id for v in repo.list_program_options("PRG-MT-2026")] == ["VAC-MT-IT-04", "VAC-MT-BIZ-05"]

    be = repo.get_by_id("VAC-BE-01")
    changed = be.model_copy(update={"minimum_gpa": 3.25})
    repo.save(changed)
    assert repo.get_by_id("VAC-BE-01").minimum_gpa == 3.25
    assert repo.list_all()[0].vacancy_id == "VAC-BE-01"  # urutan tetap saat diubah
    assert repo.get_by_id("TIDAK-ADA") is None


def test_dossiers_upsert_and_unscored_last(pool):
    repo = postgres.PostgresDossierRepository(pool, KEY)
    repo.save_dossier(_dossier("A", 60))
    repo.save_dossier(_dossier("B", None))
    repo.save_dossier(_dossier("C", 85))
    repo.save_dossier(_dossier("A", 70, RecruitmentStage.ASESMEN))

    assert [d.application_id for d in repo.list_all_dossiers()] == ["C", "A", "B"]
    a = repo.get_dossier("A")
    assert a.final_score == 70 and a.evaluation_stage == RecruitmentStage.ASESMEN
    assert repo.get_dossier("B").visual_band == VisualScoreBand.BELUM


def test_pii_is_encrypted_at_rest(pool):
    repo = postgres.PostgresDossierRepository(pool, KEY)
    pii = QuarantinedPersonalInfo(
        candidate_id="APP-PII-1",
        full_name="Nama Uji Rahasia",
        phone_number="081200000000",
        email_address="uji@contoh.test",
        religion="Agama Uji",
    )
    repo.save_quarantined_pii(pii)
    assert repo.get_quarantined_pii("APP-PII-1") == pii

    with pool.connection() as conn:
        raw = bytes(conn.execute("SELECT encrypted FROM candidate_pii").fetchone()[0])
    for value in (b"Nama Uji Rahasia", b"081200000000", b"uji@contoh.test", b"Agama Uji"):
        assert value not in raw

    wrong = postgres.PostgresDossierRepository(pool, "kunci-salah")
    with pytest.raises(Exception):
        wrong.get_quarantined_pii("APP-PII-1")


def test_submission_and_stage_history(pool):
    repo = postgres.PostgresDossierRepository(pool, KEY)
    _, submission = sanitize_and_isolate_pii(
        {
            "application_id": "APP-SUB-1",
            "vacancy_id": "VAC-BE-01",
            "full_name": "Tidak Disimpan Di Sini",
            "educations": [
                {"institution_name": "Politeknik Contoh", "degree_level": "D4/S1", "major": "Informatika", "gpa": 3.4, "graduation_year": 2020}
            ],
            "skills": ["Go"],
            "preference": {"expected_salary": 9_000_000, "current_domicile": "Bandung"},
        }
    )
    repo.save_submission(submission)
    assert repo.get_submission("APP-SUB-1") == submission
    with pool.connection() as conn:
        stored = conn.execute("SELECT submission::text FROM applications").fetchone()[0]
    assert "Tidak Disimpan" not in stored

    repo.record_stage_change("APP-SUB-1", "Seleksi", "Asesmen", None)
    repo.record_stage_change("APP-SUB-1", "Asesmen", "Ditolak", "Kualifikasi belum sesuai")
    history = repo.stage_history("APP-SUB-1")
    assert [(h["from_stage"], h["to_stage"], h["note"]) for h in history] == [
        ("Seleksi", "Asesmen", None),
        ("Asesmen", "Ditolak", "Kualifikasi belum sesuai"),
    ]


def test_assessment_store_returns_latest_for_fingerprint(pool):
    store = postgres.PostgresAssessmentStore(pool)

    def record(aid: str, when: int) -> AssessmentRecord:
        return AssessmentRecord(
            assessment_id=aid,
            application_id="APP-JEV-1",
            vacancy_id="VAC-BE-01",
            mode="rule_single",
            created_at=datetime(2026, 11, 15, 10, when, tzinfo=timezone.utc),
            requested_model="jev-latest",
            response_model="jev-1.14.0",
            rubric_version="rule-v2",
            requirement_snapshot={"vacancy_id": "VAC-BE-01"},
            input_fingerprint="f" * 64,
            answers={"skor_akhir": {"type": "score", "score": 7.0}},
        )

    store.save(record("ASM-1", 0))
    store.save(record("ASM-2", 5))
    assert store.find_by_fingerprint("f" * 64).assessment_id == "ASM-2"
    assert store.find_by_fingerprint("0" * 64) is None
    assert [r.assessment_id for r in store.history("APP-JEV-1")] == ["ASM-1", "ASM-2"]


def test_postgres_auth_store_users_sessions_and_contact_log(pool):
    from src.auth.passwords import hash_password, verify_password
    from src.auth.store import PostgresAuthStore

    store = PostgresAuthStore(pool)
    user = store.create_user("hr.pg.uji", hash_password("sandi-uji-panjang"), "hr", "HR Uji")
    with pytest.raises(ValueError):
        store.create_user("hr.pg.uji", hash_password("lain-lain-lain"), "hr")

    fetched = store.get_by_username("hr.pg.uji")
    assert fetched.role == "hr" and verify_password("sandi-uji-panjang", fetched.password_hash)

    token = store.create_session(user.id)
    assert store.user_for_token(token).username == "hr.pg.uji"
    with pool.connection() as conn:
        stored = conn.execute("SELECT token_hash FROM sessions").fetchone()[0]
    assert stored != token  # token asli tidak disimpan

    store.log_contact_access("APP-X", user.id)
    with pool.connection() as conn:
        assert conn.execute("SELECT count(*) FROM contact_access_log").fetchone()[0] == 1

    assert store.set_password("hr.pg.uji", hash_password("sandi-baru-panjang"))
    assert store.user_for_token(token) is None

    token2 = store.create_session(user.id)
    store.delete_session(token2)
    assert store.user_for_token(token2) is None

    with pool.connection() as conn:
        conn.execute("UPDATE users SET is_active = false WHERE username = 'hr.pg.uji'")
    assert store.user_for_token(store.create_session(user.id)) is None


def test_postgres_campus_store_seed_search_and_import(pool):
    from src.storage.campuses import Campus, PostgresCampusStore

    store = PostgresCampusStore(pool)
    assert len(store.list_all()) >= 40  # diisi dari kamus singkatan saat tabel kosong
    assert store.search("itb")[0].name == "Institut Teknologi Bandung"
    assert store.search("ui")[0].name == "Universitas Indonesia"

    added = store.add(Campus(name="Universitas Uji Basis Data", aliases=["UUBD"], kode_pt="997001"))
    assert store.search("uubd")[0].id == added.id
    import pytest as _pytest
    with _pytest.raises(ValueError):
        store.add(Campus(name="universitas uji basis data"))

    result = store.import_many([Campus(name="Universitas Uji Basis Data", aliases=["UUBD2"], kode_pt="997001")])
    assert result == {"added": 0, "updated": 1}
    assert set(store.get(added.id).aliases) == {"UUBD", "UUBD2"}

    store.update(added.id, added.model_copy(update={"is_active": False}))
    assert store.search("uubd") == []
    PostgresCampusStore(pool)  # tidak mengisi ulang tabel yang sudah berisi
    assert sum(1 for c in store.list_all() if c.name == "Universitas Indonesia") == 1


def test_applicant_accounts_sessions_and_links(pool):
    from src.applicants.store import PostgresApplicantStore

    store = PostgresApplicantStore(pool)
    a = store.create("kunci-a", "Pelamar A", "hash-a", "v-uji")
    with pytest.raises(ValueError):
        store.create("kunci-a", "Lain", "hash-b", "v-uji")
    assert store.get_by_key("kunci-a").id == a.id
    assert store.get_by_key("tidak-ada") is None

    token = store.create_session(a.id)
    assert store.applicant_for_token(token).display_name == "Pelamar A"
    store.delete_session(token)
    assert store.applicant_for_token(token) is None

    store.link_application(a.id, "APP-PG-1")
    store.link_application(a.id, "APP-PG-1")
    assert store.application_ids(a.id) == ["APP-PG-1"]
    other = store.create("kunci-b", "Pelamar B", "hash-b", "v-uji")
    with pool.connection() as conn:
        row = conn.execute("SELECT consent_version, consent_at IS NOT NULL FROM applicants WHERE id = %s", (a.id,)).fetchone()
    assert row == ("v-uji", True)
    assert store.application_ids(other.id) == []


def test_migration_6_turns_admin_accounts_into_hr():
    assert "test" in TEST_URL
    with ConnectionPool(TEST_URL, min_size=1, max_size=2, open=True) as p:
        with p.connection() as conn:
            conn.execute("DROP SCHEMA public CASCADE; CREATE SCHEMA public;")
            conn.execute("CREATE TABLE schema_migrations (version integer PRIMARY KEY, applied_at timestamptz NOT NULL DEFAULT now())")
            for version, sql in enumerate(postgres.MIGRATIONS[:5], start=1):  # sebelum migrasi 6
                conn.execute(sql)
                conn.execute("INSERT INTO schema_migrations (version) VALUES (%s)", (version,))
            conn.execute("INSERT INTO users (username, role, password_hash) VALUES ('lama.admin', 'admin', 'x')")
        postgres.migrate(p)
        with p.connection() as conn:
            assert conn.execute("SELECT role FROM users WHERE username = 'lama.admin'").fetchone()[0] == "hr"
            with pytest.raises(Exception):
                conn.execute("INSERT INTO users (username, role, password_hash) VALUES ('baru', 'admin', 'x')")


def test_cv_file_is_encrypted_attached_once_and_pending_files_expire(pool):
    repo = postgres.PostgresDossierRepository(pool, KEY)
    content = b"%PDF-1.4 isi cv sintetis \x00\x01\x02" * 50
    repo.save_pending_cv("tok1", 7, "cv.pdf", "application/pdf", content)
    with pool.connection() as conn:
        raw = conn.execute("SELECT encrypted FROM cv_files WHERE token = 'tok1'").fetchone()[0]
    assert b"isi cv sintetis" not in bytes(raw)  # tersimpan terenkripsi

    assert repo.attach_cv("tok1", 8, "APP-X") is False  # pelamar lain
    assert repo.attach_cv("tok1", 7, "APP-X") is True
    assert repo.attach_cv("tok1", 7, "APP-Y") is False  # sudah terpakai
    assert repo.get_cv_info("APP-X") == {"filename": "cv.pdf", "content_type": "application/pdf", "size_bytes": len(content)}
    assert repo.get_cv("APP-X") == ("cv.pdf", "application/pdf", content)
    assert repo.get_cv("APP-NONE") is None

    repo.save_pending_cv("tok2", 7, "lama.pdf", "application/pdf", b"%PDF-")
    with pool.connection() as conn:
        conn.execute("UPDATE cv_files SET created_at = now() - interval '25 hours' WHERE token = 'tok2'")
    repo.save_pending_cv("tok3", 7, "baru.pdf", "application/pdf", b"%PDF-")  # menyapu berkas kedaluwarsa
    with pool.connection() as conn:
        tokens = {r[0] for r in conn.execute("SELECT token FROM cv_files")}
    assert tokens == {"tok1", "tok3"}


def test_delete_vacancy_removes_all_its_applications_and_only_those(pool):
    repo = postgres.PostgresDossierRepository(pool, KEY)
    vacancies = postgres.PostgresVacancyRepository(pool)
    for v in default_vacancies()[:2]:
        vacancies.save(v)
    keep_id, gone_id = default_vacancies()[0].vacancy_id, default_vacancies()[1].vacancy_id
    for app_id, vid in (("APP-KEEP", keep_id), ("APP-GONE1", gone_id), ("APP-GONE2", gone_id)):
        dossier = _dossier(app_id, 70).model_copy(update={"vacancy_id": vid})
        repo.save_dossier(dossier)
        with pool.connection() as conn:
            conn.execute("INSERT INTO applications (application_id, vacancy_id, submission) VALUES (%s, %s, '{}')", (app_id, vid))
            conn.execute("INSERT INTO candidate_pii (application_id, encrypted) VALUES (%s, pgp_sym_encrypt('x', %s))", (app_id, KEY))
        repo.save_pending_cv("tok-" + app_id, 1, "cv.pdf", "application/pdf", b"%PDF-")
        repo.attach_cv("tok-" + app_id, 1, app_id)
    assert repo.delete_for_vacancy(gone_id) == 2
    assert vacancies.delete(gone_id) is True and vacancies.get_by_id(gone_id) is None
    with pool.connection() as conn:
        left = {r[0] for r in conn.execute("SELECT application_id FROM applications")}
        cvs = {r[0] for r in conn.execute("SELECT application_id FROM cv_files")}
        pii = {r[0] for r in conn.execute("SELECT application_id FROM candidate_pii")}
    assert left == cvs == pii == {"APP-KEEP"}
    assert repo.get_dossier("APP-KEEP") is not None and repo.get_dossier("APP-GONE1") is None
    assert vacancies.get_by_id(keep_id) is not None


def test_hr_reviews_upsert_per_reviewer_and_follow_vacancy_delete(pool):
    from src.domain.hr_review import HrReview

    repo = postgres.PostgresDossierRepository(pool, KEY)
    repo.save_dossier(_dossier("APP-HR1", 60))

    def review(reviewer, score):
        return HrReview(
            application_id="APP-HR1", reviewer=reviewer, score=score, category="Sedang", interview=True,
            updated_at=datetime.now(timezone.utc).isoformat(),
        )

    repo.save_hr_review(review("hr.a", 70))
    repo.save_hr_review(review("hr.b", 55))
    repo.save_hr_review(review("hr.a", 72))  # menimpa milik hr.a saja
    assert repo.get_hr_review("APP-HR1", "hr.a").score == 72
    assert [(r.reviewer, r.score) for r in repo.list_hr_reviews()] == [("hr.a", 72), ("hr.b", 55)]
    assert repo.get_hr_review("APP-HR1", "hr.c") is None

    repo.delete_for_vacancy("VAC-BE-01")
    assert repo.list_hr_reviews() == []
