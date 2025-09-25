# modular/tests/test_llm_service_app.py

import pytest
from fastapi.testclient import TestClient
try:
    from modular.llm_service.app import app
except ModuleNotFoundError:
    from llm_service.app import app

try:
    from modular.common.schemas import ChatRequest, ChatResponse, HealthResponse
except ModuleNotFoundError:
    from common.schemas import ChatRequest, ChatResponse, HealthResponse

try:
    from modular.llm_service.app import generate_reply, run_information_task
except ModuleNotFoundError:
    from llm_service.app import generate_reply, run_information_task

@pytest.fixture
def client():
    return TestClient(app)

def test_health_llm(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

def test_chat_non_streaming(monkeypatch, client):
    # Force generate_reply to return a canned string
    monkeypatch.setattr("llm_service.app.generate_reply", lambda msg: "hello back")
    payload = {"message": "hi"}
    r = client.post("/chat", json=payload)
    assert r.status_code == 200
    assert r.json() == {"reply": "hello back"}

def test_chat_stream(monkeypatch, client):
    # Simulate run_information_task yielding chunks
    def fake_run(msg):
        for t in ["A", "B", "C"]:
            yield t

    monkeypatch.setattr("llm_service.app.run_information_task", fake_run)

    resp = client.post("/chat/stream", json={"message": "stream me"})
    assert resp.status_code == 200
    text = resp.text
    # should contain three data events
    assert text.count("data:") == 3
    assert "A" in text
    assert "C" in text
