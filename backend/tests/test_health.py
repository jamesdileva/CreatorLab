"""Sprint 0.1 — backend health check must return ok."""
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_returns_ok():
    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["service"] == "creatorlab"


def test_cors_preflight_allowed():
    """Sprint 26.8.1: cross-origin UI calls (JSON content-type) preflight
    with OPTIONS; the packaged/dev UI was failing 405 without CORS."""
    res = client.options(
        "/api/creators",
        headers={
            "Origin": "http://127.0.0.1:8001",
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "content-type",
        },
    )
    assert res.status_code == 200
    assert res.headers["access-control-allow-origin"] == "http://127.0.0.1:8001"
    assert "GET" in res.headers["access-control-allow-methods"]
