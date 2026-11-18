"""Server untuk uji e2e: aplikasi asli dengan Jev tiruan (tidak pernah memanggil TypeSafe).

    DATABASE_URL=postgresql:///candidate_screening_test PII_ENCRYPTION_KEY=... \
        .venv/bin/uvicorn tests.e2e_app:app --port 8010

Jangan dipakai di production. Server menolak jalan bila DATABASE_URL bukan database uji.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

if "test" not in os.environ.get("DATABASE_URL", ""):
    raise SystemExit("tests.e2e_app hanya boleh memakai database uji (DATABASE_URL harus memuat 'test').")

sys.path.insert(0, str(Path(__file__).resolve().parent))

from fake_jev import FakeJev  # noqa: E402
from src.api import routes  # noqa: E402
from src.api.main import app  # noqa: E402,F401
from src.screening.jev_client import JevAssessor  # noqa: E402

_client = FakeJev().client()
routes._jev_client = _client
routes._assessor = JevAssessor(_client, routes._assessment_store)
