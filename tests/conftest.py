"""Konfigurasi uji.

Docling dimatikan secara bawaan agar uji cepat (memuat modelnya ~20 detik).
Uji yang memang menguji Docling menyalakannya sendiri dan hanya berjalan
bila RUN_DOCLING_TESTS=1.
"""

import os

os.environ.setdefault("CV_READER", "basic")

# Uji memakai penyimpanan memori. Uji PostgreSQL memakai TEST_DATABASE_URL sendiri.
os.environ["DATABASE_URL"] = ""
os.environ["DISABLE_ASSESSMENT_RETRY"] = "1"


import pytest


@pytest.fixture(autouse=True)
def fake_jev(monkeypatch):
    """Penilaian selalu memakai Jev; uji memakai Jev tiruan agar tidak pernah memanggil TypeSafe.

    Uji yang butuh perilaku Jev khusus tetap bisa memasang assessor sendiri dengan monkeypatch.
    """
    from fake_jev import FakeJev
    from src.api import routes
    from src.screening.assessment_log import InMemoryAssessmentStore
    from src.screening.jev_client import JevAssessor

    fake = FakeJev()
    client = fake.client()
    monkeypatch.setattr(routes, "_jev_client", client)
    monkeypatch.setattr(routes, "_assessor", JevAssessor(client, InMemoryAssessmentStore()))
    yield fake
