"""Uji master daftar kampus (Rule Screening Bagian 4: saran isian formulir)."""

from __future__ import annotations

from starlette.testclient import TestClient

from auth_helpers import login_as_hr
from src.api.main import app
from src.storage.campuses import parse_campus_csv
from test_admin import admin_client


def test_public_search_prefers_exact_abbreviation():
    client = TestClient(app)
    names = [c["name"] for c in client.get("/api/v1/campuses", params={"q": "ITB"}).json()]
    assert names[0] == "Institut Teknologi Bandung"
    names = [c["name"] for c in client.get("/api/v1/campuses", params={"q": "ui"}).json()]
    assert names[0] == "Universitas Indonesia"
    assert client.get("/api/v1/campuses", params={"q": "u"}).json() == []  # minimal 2 huruf
    assert "Universitas Gadjah Mada" in [c["name"] for c in client.get("/api/v1/campuses", params={"q": "gadjah"}).json()]


def test_campus_menu_needs_login_and_is_open_to_hr():
    # Breakdown 2.4: HR dan admin punya akses yang sama
    hr = TestClient(app)
    login_as_hr(hr)
    assert hr.get("/api/v1/admin/campuses").status_code == 200
    assert TestClient(app).post("/api/v1/admin/campuses", json={"name": "Kampus X"}).status_code == 401


def test_admin_adds_and_edits_campus():
    client = admin_client()
    res = client.post("/api/v1/admin/campuses", json={"name": "Politeknik Uji Coba", "aliases": ["PUC"], "kode_pt": "999001"})
    assert res.status_code == 201, res.text
    cid = res.json()["id"]
    assert TestClient(app).get("/api/v1/campuses", params={"q": "puc"}).json()[0]["name"] == "Politeknik Uji Coba"

    dup = client.post("/api/v1/admin/campuses", json={"name": "politeknik uji coba"})
    assert dup.status_code == 409
    dup_code = client.post("/api/v1/admin/campuses", json={"name": "Kampus Lain", "kode_pt": "999001"})
    assert dup_code.status_code == 409

    res = client.put(f"/api/v1/admin/campuses/{cid}", json={"name": "Politeknik Uji Coba", "aliases": ["PUC"], "kode_pt": "999001", "is_active": False})
    assert res.status_code == 200
    assert TestClient(app).get("/api/v1/campuses", params={"q": "puc"}).json() == []  # nonaktif tidak disarankan


def test_csv_import_adds_and_updates_by_code():
    client = admin_client()
    csv_text = "kode_pt,nama,singkatan\n998001,Universitas Impor Satu,UIS;Unimsa\n998002,Institut Impor Dua,\n"
    res = client.post("/api/v1/admin/campuses/import", json={"csv": csv_text})
    assert res.status_code == 200 and res.json() == {"added": 2, "updated": 0}

    res = client.post("/api/v1/admin/campuses/import", json={"csv": "998001,Universitas Impor Satu,UNIS\n"})
    assert res.json() == {"added": 0, "updated": 1}
    found = TestClient(app).get("/api/v1/campuses", params={"q": "unis"}).json()[0]
    assert found["name"] == "Universitas Impor Satu" and set(found["aliases"]) == {"UIS", "Unimsa", "UNIS"}

    bad = client.post("/api/v1/admin/campuses/import", json={"csv": "hanya-satu-kolom\n"})
    assert bad.status_code == 422


def test_parse_csv_cleans_values():
    rows = parse_campus_csv("kode_pt,nama,singkatan\n 001 ,  Universitas   Contoh , UC ; uc ;\n\n")
    assert len(rows) == 1
    assert rows[0].kode_pt == "001" and rows[0].name == "Universitas Contoh" and rows[0].aliases == ["UC"]
