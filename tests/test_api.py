from fastapi.testclient import TestClient

from supply_agent.api import app


def test_health():
    assert TestClient(app).get("/health").json() == {"status": "ok"}


def test_ask_rejects_missing_key(monkeypatch):
    monkeypatch.setenv("VIEWER_API_KEY", "test-key")
    assert TestClient(app).post("/ask", json={"question": "hi"}).status_code == 401


def test_ask_requires_question(monkeypatch):
    monkeypatch.setenv("VIEWER_API_KEY", "test-key")
    r = TestClient(app).post("/ask", json={}, headers={"x-api-key": "test-key"})
    assert r.status_code == 422