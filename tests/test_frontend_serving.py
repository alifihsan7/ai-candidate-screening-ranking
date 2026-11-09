"""
Integration test to verify that FastAPI serves the compiled React frontend SPA.
"""

from __future__ import annotations
from starlette.testclient import TestClient
from src.api.main import app

client = TestClient(app)


def test_serve_frontend_index():
    response = client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers.get("content-type", "")
    assert "<!doctype html>" in response.text.lower()
    assert "TIG Recruitment" in response.text or "vite" in response.text or "root" in response.text


def test_serve_frontend_spa_fallback_route():
    # Any unknown path that is not /api/ should fallback to index.html for React Router / SPA routing
    response = client.get("/hr/leaderboard")
    assert response.status_code == 200
    assert "text/html" in response.headers.get("content-type", "")
    assert "<!doctype html>" in response.text.lower()
