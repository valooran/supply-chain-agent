from fastapi.testclient import TestClient

from supply_agent.api import app


def test_health():
    assert TestClient(app).get("/health").json() == {"status": "ok"}


def test_ask_requires_question():
    assert TestClient(app).post("/ask", json={}).status_code == 422