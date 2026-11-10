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
    assert "Candidate Screening" in response.text or "vite" in response.text or "root" in response.text


def test_serve_frontend_spa_fallback_route():
    # Any unknown path that is not /api/ should fallback to index.html for React Router / SPA routing
    response = client.get("/hr/leaderboard")
    assert response.status_code == 200
    assert "text/html" in response.headers.get("content-type", "")
    assert "<!doctype html>" in response.text.lower()


def test_serve_frontend_path_traversal_prevention():
    # Path traversal attack attempting to read files outside dist/ must fallback to index.html
    response = client.get("/../package.json")
    assert response.status_code == 200
    assert "text/html" in response.headers.get("content-type", "")
    assert "<!doctype html>" in response.text.lower()
    assert '"name": "frontend"' not in response.text


def test_cors_policy_restricted_allowlist():
    # Allowed origin gets reflected with credentials allowed
    res_allowed = client.get("/api/v1/vacancies", headers={"Origin": "http://localhost:5173"})
    assert res_allowed.headers.get("access-control-allow-origin") == "http://localhost:5173"
    assert res_allowed.headers.get("access-control-allow-credentials") == "true"

    # Malicious origin is rejected and NOT allowed
    res_malicious = client.get("/api/v1/vacancies", headers={"Origin": "https://malicious-attacker.com"})
    assert res_malicious.headers.get("access-control-allow-origin") is None
