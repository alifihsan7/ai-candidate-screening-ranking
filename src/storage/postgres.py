"""
Penyimpanan permanen di PostgreSQL (database `candidate_screening`).

Dipakai bila `DATABASE_URL` diisi. Data pribadi kandidat (nama, kontak,
tanggal lahir, gender, agama, media sosial) disimpan terenkripsi dengan
`pgp_sym_encrypt` memakai kunci `PII_ENCRYPTION_KEY`; tabel lain tidak memuat
data pribadi.

Skema dibuat dan diperbarui otomatis saat layanan mulai (`MIGRATIONS`).
"""

from __future__ import annotations

import logging
import os
from typing import List, Optional

from psycopg.types.json import Jsonb
from psycopg_pool import ConnectionPool

from src.domain.schemas import (
    CandidateFormSubmission,
    CandidateScoreDossier,
    JobPositionRequirement,
    QuarantinedPersonalInfo,
)
from src.domain.hr_review import HrReview
from src.screening.assessment_log import AssessmentRecord

logger = logging.getLogger(__name__)

# Setiap entri dijalankan sekali, berurutan. Jangan ubah entri lama; tambahkan entri baru.
MIGRATIONS: List[str] = [
    # 1: skema awal
    """
    CREATE EXTENSION IF NOT EXISTS pgcrypto;

    CREATE TABLE vacancies (
        vacancy_id   text PRIMARY KEY,
        program_id   text,
        sort_order   integer NOT NULL DEFAULT 0,
        data         jsonb NOT NULL,
        created_at   timestamptz NOT NULL DEFAULT now(),
        updated_at   timestamptz NOT NULL DEFAULT now()
    );
    CREATE INDEX vacancies_program_idx ON vacancies (program_id, sort_order);

    -- Formulir lamaran tanpa data pribadi (hasil sanitize_and_isolate_pii)
    CREATE TABLE applications (
        application_id text PRIMARY KEY,
        vacancy_id     text NOT NULL,
        submission     jsonb NOT NULL,
        created_at     timestamptz NOT NULL DEFAULT now()
    );

    -- Data pribadi terpisah dan terenkripsi
    CREATE TABLE candidate_pii (
        application_id text PRIMARY KEY,
        encrypted      bytea NOT NULL,
        created_at     timestamptz NOT NULL DEFAULT now()
    );

    CREATE TABLE dossiers (
        application_id   text PRIMARY KEY,
        vacancy_id       text NOT NULL,
        final_score      integer,
        visual_band      text NOT NULL,
        evaluation_stage text NOT NULL,
        data             jsonb NOT NULL,
        updated_at       timestamptz NOT NULL DEFAULT now()
    );
    CREATE INDEX dossiers_vacancy_idx ON dossiers (vacancy_id);

    -- Riwayat perubahan status oleh HR (Rule Bagian 6: status diubah manual)
    CREATE TABLE stage_history (
        id             bigserial PRIMARY KEY,
        application_id text NOT NULL,
        from_stage     text,
        to_stage       text NOT NULL,
        note           text,
        changed_at     timestamptz NOT NULL DEFAULT now()
    );
    CREATE INDEX stage_history_app_idx ON stage_history (application_id, changed_at);

    -- Catatan penilaian Jev (satu baris per permintaan, tidak pernah diubah)
    CREATE TABLE assessment_records (
        assessment_id     text PRIMARY KEY,
        application_id    text NOT NULL,
        vacancy_id        text NOT NULL,
        input_fingerprint text NOT NULL,
        mode              text NOT NULL,
        created_at        timestamptz NOT NULL,
        data              jsonb NOT NULL
    );
    CREATE INDEX assessment_fingerprint_idx ON assessment_records (input_fingerprint, created_at DESC);
    CREATE INDEX assessment_app_idx ON assessment_records (application_id, created_at);
    """,
    # 2: akun HR/admin, sesi login, dan log akses kontak kandidat
    """
    CREATE TABLE users (
        id            bigserial PRIMARY KEY,
        username      text NOT NULL UNIQUE,
        display_name  text NOT NULL DEFAULT '',
        role          text NOT NULL CHECK (role IN ('hr', 'admin')),
        password_hash text NOT NULL,
        is_active     boolean NOT NULL DEFAULT true,
        created_at    timestamptz NOT NULL DEFAULT now(),
        last_login_at timestamptz
    );

    -- Token sesi disimpan sebagai hash SHA-256, bukan token aslinya
    CREATE TABLE sessions (
        token_hash  text PRIMARY KEY,
        user_id     bigint NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        created_at  timestamptz NOT NULL DEFAULT now(),
        expires_at  timestamptz NOT NULL
    );
    CREATE INDEX sessions_user_idx ON sessions (user_id);

    -- Setiap pembukaan kontak kandidat oleh HR dicatat
    CREATE TABLE contact_access_log (
        id             bigserial PRIMARY KEY,
        application_id text NOT NULL,
        user_id        bigint NOT NULL REFERENCES users(id),
        accessed_at    timestamptz NOT NULL DEFAULT now()
    );
    CREATE INDEX contact_access_app_idx ON contact_access_log (application_id, accessed_at);
    """,
    # 3: master daftar kampus (Rule Bagian 4: hanya untuk saran isian formulir, tanpa tier)
    """
    CREATE TABLE campuses (
        id         bigserial PRIMARY KEY,
        name       text NOT NULL,
        aliases    text[] NOT NULL DEFAULT '{}',
        kode_pt    text UNIQUE,
        is_active  boolean NOT NULL DEFAULT true,
        created_at timestamptz NOT NULL DEFAULT now(),
        updated_at timestamptz NOT NULL DEFAULT now()
    );
    CREATE UNIQUE INDEX campuses_name_idx ON campuses (lower(name));
    """,
    # 4: siapa yang mengubah status kandidat
    """
    ALTER TABLE stage_history ADD COLUMN changed_by text;
    """,
    # 5: akun pelamar (terpisah dari akun HR/admin) dan tautan ke lamarannya
    """
    CREATE TABLE applicants (
        id            bigserial PRIMARY KEY,
        email_key     text NOT NULL UNIQUE,
        display_name  text NOT NULL DEFAULT '',
        password_hash text NOT NULL,
        created_at    timestamptz NOT NULL DEFAULT now(),
        last_login_at timestamptz
    );

    CREATE TABLE applicant_sessions (
        token_hash   text PRIMARY KEY,
        applicant_id bigint NOT NULL REFERENCES applicants(id) ON DELETE CASCADE,
        created_at   timestamptz NOT NULL DEFAULT now(),
        expires_at   timestamptz NOT NULL
    );
    CREATE INDEX applicant_sessions_idx ON applicant_sessions (applicant_id);

    CREATE TABLE applicant_applications (
        application_id text PRIMARY KEY,
        applicant_id   bigint NOT NULL REFERENCES applicants(id) ON DELETE CASCADE,
        created_at     timestamptz NOT NULL DEFAULT now()
    );
    CREATE INDEX applicant_applications_idx ON applicant_applications (applicant_id, created_at);
    """,
    # 6: peran HR dan admin digabung menjadi satu peran "hr" (breakdown 2.4)
    """
    UPDATE users SET role = 'hr' WHERE role <> 'hr';
    ALTER TABLE users DROP CONSTRAINT users_role_check;
    ALTER TABLE users ADD CONSTRAINT users_role_check CHECK (role = 'hr');
    """,
    # 7: persetujuan pelamar saat membuat akun (versi teks dan waktunya)
    """
    ALTER TABLE applicants ADD COLUMN consent_version text;
    ALTER TABLE applicants ADD COLUMN consent_at timestamptz;
    """,
    # 8: jenis data yang dibuka Recruiter pada catatan akses (kontak atau data sensitif)
    """
    ALTER TABLE contact_access_log ADD COLUMN kind text NOT NULL DEFAULT 'kontak';
    """,
    # 9: berkas CV pelamar (terenkripsi). application_id kosong = baru diunggah, belum dikirim bersama lamaran
    """
    CREATE TABLE cv_files (
        token          text PRIMARY KEY,
        applicant_id   bigint NOT NULL,
        application_id text UNIQUE,
        filename       text NOT NULL,
        content_type   text NOT NULL,
        size_bytes     integer NOT NULL,
        encrypted      bytea NOT NULL,
        created_at     timestamptz NOT NULL DEFAULT now()
    );
    CREATE INDEX cv_files_pending_idx ON cv_files (created_at) WHERE application_id IS NULL;
    """,
    # 10: penilaian manual HR untuk kalibrasi skor (satu baris per lamaran per penilai)
    """
    CREATE TABLE hr_reviews (
        application_id text NOT NULL,
        reviewer       text NOT NULL,
        data           jsonb NOT NULL,
        updated_at     timestamptz NOT NULL DEFAULT now(),
        PRIMARY KEY (application_id, reviewer)
    );
    """,
]


def migrate(pool: ConnectionPool) -> None:
    with pool.connection() as conn:
        conn.execute("SELECT pg_advisory_xact_lock(724001)")
        conn.execute(
            "CREATE TABLE IF NOT EXISTS schema_migrations ("
            " version integer PRIMARY KEY, applied_at timestamptz NOT NULL DEFAULT now())"
        )
        applied = {row[0] for row in conn.execute("SELECT version FROM schema_migrations")}
        for version, sql in enumerate(MIGRATIONS, start=1):
            if version in applied:
                continue
            conn.execute(sql)
            conn.execute("INSERT INTO schema_migrations (version) VALUES (%s)", (version,))
            logger.warning("Migrasi database %s diterapkan", version)


def open_pool(database_url: str) -> ConnectionPool:
    pool = ConnectionPool(database_url, min_size=1, max_size=5, open=True, kwargs={"autocommit": False})
    migrate(pool)
    return pool


class PostgresVacancyRepository:
    def __init__(self, pool: ConnectionPool) -> None:
        self._pool = pool

    def list_all(self) -> List[JobPositionRequirement]:
        with self._pool.connection() as conn:
            rows = conn.execute("SELECT data FROM vacancies ORDER BY sort_order, vacancy_id").fetchall()
        return [JobPositionRequirement.model_validate(r[0]) for r in rows]

    def get_by_id(self, vacancy_id: str) -> Optional[JobPositionRequirement]:
        with self._pool.connection() as conn:
            row = conn.execute("SELECT data FROM vacancies WHERE vacancy_id = %s", (vacancy_id,)).fetchone()
        return JobPositionRequirement.model_validate(row[0]) if row else None

    def list_program_options(self, program_id: str) -> List[JobPositionRequirement]:
        with self._pool.connection() as conn:
            rows = conn.execute(
                "SELECT data FROM vacancies WHERE program_id = %s ORDER BY sort_order, vacancy_id", (program_id,)
            ).fetchall()
        return [JobPositionRequirement.model_validate(r[0]) for r in rows]

    def save(self, vacancy: JobPositionRequirement, sort_order: Optional[int] = None) -> None:
        with self._pool.connection() as conn:
            if sort_order is None:
                row = conn.execute(
                    "SELECT sort_order FROM vacancies WHERE vacancy_id = %s", (vacancy.vacancy_id,)
                ).fetchone()
                sort_order = row[0] if row else conn.execute(
                    "SELECT coalesce(max(sort_order), 0) + 1 FROM vacancies"
                ).fetchone()[0]
            conn.execute(
                """
                INSERT INTO vacancies (vacancy_id, program_id, sort_order, data)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (vacancy_id) DO UPDATE
                SET program_id = excluded.program_id, sort_order = excluded.sort_order,
                    data = excluded.data, updated_at = now()
                """,
                (vacancy.vacancy_id, vacancy.program_id, sort_order, Jsonb(vacancy.model_dump(mode="json"))),
            )

    def sort_order(self, vacancy_id: str) -> Optional[int]:
        with self._pool.connection() as conn:
            row = conn.execute("SELECT sort_order FROM vacancies WHERE vacancy_id = %s", (vacancy_id,)).fetchone()
        return row[0] if row else None

    def count(self) -> int:
        with self._pool.connection() as conn:
            return conn.execute("SELECT count(*) FROM vacancies").fetchone()[0]

    def delete(self, vacancy_id: str) -> bool:
        with self._pool.connection() as conn:
            return conn.execute("DELETE FROM vacancies WHERE vacancy_id = %s", (vacancy_id,)).rowcount == 1


class PostgresDossierRepository:
    def __init__(self, pool: ConnectionPool, pii_key: str) -> None:
        if not pii_key:
            raise RuntimeError("PII_ENCRYPTION_KEY wajib diisi bila DATABASE_URL dipakai.")
        self._pool = pool
        self._pii_key = pii_key

    # --- dossier ---
    def save_dossier(self, dossier: CandidateScoreDossier) -> None:
        with self._pool.connection() as conn:
            conn.execute(
                """
                INSERT INTO dossiers (application_id, vacancy_id, final_score, visual_band, evaluation_stage, data)
                VALUES (%s, %s, %s, %s, %s, %s)
                ON CONFLICT (application_id) DO UPDATE
                SET vacancy_id = excluded.vacancy_id, final_score = excluded.final_score,
                    visual_band = excluded.visual_band, evaluation_stage = excluded.evaluation_stage,
                    data = excluded.data, updated_at = now()
                """,
                (
                    dossier.application_id,
                    dossier.vacancy_id,
                    dossier.final_score,
                    dossier.visual_band.value,
                    dossier.evaluation_stage.value,
                    Jsonb(dossier.model_dump(mode="json")),
                ),
            )

    def get_dossier(self, candidate_id: str) -> Optional[CandidateScoreDossier]:
        with self._pool.connection() as conn:
            row = conn.execute("SELECT data FROM dossiers WHERE application_id = %s", (candidate_id,)).fetchone()
        return CandidateScoreDossier.model_validate(row[0]) if row else None

    def list_all_dossiers(self) -> List[CandidateScoreDossier]:
        with self._pool.connection() as conn:
            rows = conn.execute(
                "SELECT data FROM dossiers ORDER BY final_score DESC NULLS LAST, updated_at DESC"
            ).fetchall()
        return [CandidateScoreDossier.model_validate(r[0]) for r in rows]

    def list_dossiers_by_vacancy(self, vacancy_id: str) -> List[CandidateScoreDossier]:
        with self._pool.connection() as conn:
            rows = conn.execute(
                "SELECT data FROM dossiers WHERE vacancy_id = %s ORDER BY final_score DESC NULLS LAST",
                (vacancy_id,),
            ).fetchall()
        return [CandidateScoreDossier.model_validate(r[0]) for r in rows]

    # --- formulir bersih ---
    def save_submission(self, submission: CandidateFormSubmission) -> None:
        with self._pool.connection() as conn:
            conn.execute(
                """
                INSERT INTO applications (application_id, vacancy_id, submission) VALUES (%s, %s, %s)
                ON CONFLICT (application_id) DO UPDATE
                SET vacancy_id = excluded.vacancy_id, submission = excluded.submission
                """,
                (submission.application_id, submission.vacancy_id, Jsonb(submission.model_dump(mode="json"))),
            )

    def get_submission(self, application_id: str) -> Optional[CandidateFormSubmission]:
        with self._pool.connection() as conn:
            row = conn.execute(
                "SELECT submission FROM applications WHERE application_id = %s", (application_id,)
            ).fetchone()
        return CandidateFormSubmission.model_validate(row[0]) if row else None

    def delete_for_vacancy(self, vacancy_id: str) -> int:
        """Menghapus semua lamaran lowongan ini beserta dossier, data pribadi, penilaian, penilaian HR, riwayat tahap, CV, dan catatan aksesnya."""
        with self._pool.connection() as conn:
            conn.execute(
                "CREATE TEMP TABLE hapus_lamaran ON COMMIT DROP AS "
                "SELECT application_id FROM applications WHERE vacancy_id = %s "
                "UNION SELECT application_id FROM dossiers WHERE vacancy_id = %s",
                (vacancy_id, vacancy_id),
            )
            count = conn.execute("SELECT count(*) FROM hapus_lamaran").fetchone()[0]
            for table in (
                "contact_access_log", "stage_history", "assessment_records", "cv_files", "hr_reviews", "dossiers",
                "candidate_pii", "applicant_applications", "applications",
            ):
                conn.execute(f"DELETE FROM {table} WHERE application_id IN (SELECT application_id FROM hapus_lamaran)")
            return count

    # --- berkas CV (terenkripsi) ---
    def save_pending_cv(
        self, token: str, applicant_id: int, filename: str, content_type: str, content: bytes
    ) -> None:
        """Menyimpan CV yang baru diunggah; berkas yang tidak pernah dikirim bersama lamaran dibuang setelah 24 jam."""
        with self._pool.connection() as conn:
            conn.execute(
                "DELETE FROM cv_files WHERE application_id IS NULL AND created_at < now() - interval '24 hours'"
            )
            conn.execute(
                """
                INSERT INTO cv_files (token, applicant_id, filename, content_type, size_bytes, encrypted)
                VALUES (%s, %s, %s, %s, %s, pgp_sym_encrypt_bytea(%s, %s))
                """,
                (token, applicant_id, filename, content_type, len(content), content, self._pii_key),
            )

    def attach_cv(self, token: str, applicant_id: int, application_id: str) -> bool:
        """Menautkan CV ke lamaran. Hanya berkas milik pelamar yang sama dan belum tertaut."""
        with self._pool.connection() as conn:
            cur = conn.execute(
                "UPDATE cv_files SET application_id = %s "
                "WHERE token = %s AND applicant_id = %s AND application_id IS NULL",
                (application_id, token, applicant_id),
            )
            return cur.rowcount == 1

    def get_cv_info(self, application_id: str) -> Optional[dict]:
        with self._pool.connection() as conn:
            row = conn.execute(
                "SELECT filename, content_type, size_bytes FROM cv_files WHERE application_id = %s",
                (application_id,),
            ).fetchone()
        return {"filename": row[0], "content_type": row[1], "size_bytes": row[2]} if row else None

    def get_cv(self, application_id: str) -> Optional[tuple]:
        """(nama berkas, jenis isi, isi berkas) atau None."""
        with self._pool.connection() as conn:
            row = conn.execute(
                "SELECT filename, content_type, pgp_sym_decrypt_bytea(encrypted, %s) FROM cv_files "
                "WHERE application_id = %s",
                (self._pii_key, application_id),
            ).fetchone()
        return (row[0], row[1], bytes(row[2])) if row else None

    # --- penilaian manual HR (kalibrasi) ---
    def save_hr_review(self, review: HrReview) -> None:
        with self._pool.connection() as conn:
            conn.execute(
                """
                INSERT INTO hr_reviews (application_id, reviewer, data) VALUES (%s, %s, %s)
                ON CONFLICT (application_id, reviewer) DO UPDATE SET data = excluded.data, updated_at = now()
                """,
                (review.application_id, review.reviewer, Jsonb(review.model_dump(mode="json"))),
            )

    def get_hr_review(self, application_id: str, reviewer: str) -> Optional[HrReview]:
        with self._pool.connection() as conn:
            row = conn.execute(
                "SELECT data FROM hr_reviews WHERE application_id = %s AND reviewer = %s", (application_id, reviewer)
            ).fetchone()
        return HrReview.model_validate(row[0]) if row else None

    def list_hr_reviews(self) -> List[HrReview]:
        with self._pool.connection() as conn:
            rows = conn.execute("SELECT data FROM hr_reviews ORDER BY application_id, reviewer").fetchall()
        return [HrReview.model_validate(r[0]) for r in rows]

    # --- data pribadi (terenkripsi) ---
    def save_quarantined_pii(self, pii: QuarantinedPersonalInfo) -> None:
        with self._pool.connection() as conn:
            conn.execute(
                """
                INSERT INTO candidate_pii (application_id, encrypted)
                VALUES (%s, pgp_sym_encrypt(%s, %s))
                ON CONFLICT (application_id) DO UPDATE SET encrypted = excluded.encrypted
                """,
                (pii.candidate_id, pii.model_dump_json(), self._pii_key),
            )

    def get_quarantined_pii(self, candidate_id: str) -> Optional[QuarantinedPersonalInfo]:
        with self._pool.connection() as conn:
            row = conn.execute(
                "SELECT pgp_sym_decrypt(encrypted, %s) FROM candidate_pii WHERE application_id = %s",
                (self._pii_key, candidate_id),
            ).fetchone()
        return QuarantinedPersonalInfo.model_validate_json(row[0]) if row else None

    # --- riwayat status ---
    def record_stage_change(
        self,
        application_id: str,
        from_stage: Optional[str],
        to_stage: str,
        note: Optional[str],
        changed_by: Optional[str] = None,
    ) -> None:
        with self._pool.connection() as conn:
            conn.execute(
                "INSERT INTO stage_history (application_id, from_stage, to_stage, note, changed_by) "
                "VALUES (%s, %s, %s, %s, %s)",
                (application_id, from_stage, to_stage, note, changed_by),
            )

    def stage_history(self, application_id: str) -> List[dict]:
        with self._pool.connection() as conn:
            rows = conn.execute(
                "SELECT from_stage, to_stage, note, changed_at, changed_by FROM stage_history "
                "WHERE application_id = %s ORDER BY changed_at, id",
                (application_id,),
            ).fetchall()
        return [
            {"from_stage": r[0], "to_stage": r[1], "note": r[2], "changed_at": r[3].isoformat(), "changed_by": r[4]}
            for r in rows
        ]


class PostgresAssessmentStore:
    def __init__(self, pool: ConnectionPool) -> None:
        self._pool = pool

    def find_by_fingerprint(self, fingerprint: str) -> Optional[AssessmentRecord]:
        with self._pool.connection() as conn:
            row = conn.execute(
                "SELECT data FROM assessment_records WHERE input_fingerprint = %s ORDER BY created_at DESC LIMIT 1",
                (fingerprint,),
            ).fetchone()
        return AssessmentRecord.model_validate(row[0]) if row else None

    def save(self, record: AssessmentRecord) -> None:
        with self._pool.connection() as conn:
            conn.execute(
                """
                INSERT INTO assessment_records
                    (assessment_id, application_id, vacancy_id, input_fingerprint, mode, created_at, data)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    record.assessment_id,
                    record.application_id,
                    record.vacancy_id,
                    record.input_fingerprint,
                    record.mode,
                    record.created_at,
                    Jsonb(record.model_dump(mode="json")),
                ),
            )

    def history(self, application_id: str) -> List[AssessmentRecord]:
        with self._pool.connection() as conn:
            rows = conn.execute(
                "SELECT data FROM assessment_records WHERE application_id = %s ORDER BY created_at",
                (application_id,),
            ).fetchall()
        return [AssessmentRecord.model_validate(r[0]) for r in rows]


def database_url() -> str:
    return os.environ.get("DATABASE_URL", "").strip()


def pii_key() -> str:
    return os.environ.get("PII_ENCRYPTION_KEY", "").strip()
