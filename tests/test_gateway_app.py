# modular/tests/test_gateway_app.py

import pytest
from fastapi.testclient import TestClient
try:
    from modular.gateway_service.app import app
except ModuleNotFoundError:
    from gateway_service.app import app

try:
    from modular.gateway_service.app import _post_json, _get_json
except ModuleNotFoundError:
    from gateway_service.app import _post_json, _get_json

try:
    from modular.common.schemas import ChatResponse, SuggestResponse, HealthResponse
except ModuleNotFoundError:
    from common.schemas import ChatResponse, SuggestResponse, HealthResponse

@pytest.fixture
def client():
    return TestClient(app)

def test_health_endpoint(client):
    r = client.get("/health")
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "ok"

@ pytest.mark.parametrize("path, payload, expected_key", [
    ("/chat", {"message": "hello"}, "reply"),
])
def test_chat_success(monkeypatch, client, path, payload, expected_key):
    # Mock downstream LLM and verifier calls
    async def fake_post(url, payload, timeout):
        if url.endswith("/chat"):
            return {"reply": "ok reply"}
        if url.endswith("/verify"):
            return {"ok": True, "issues": []}
        return {}

    monkeypatch.setattr("gateway_service.app._post_json", fake_post)

    r = client.post(path, json=payload)
    assert r.status_code == 200
    assert expected_key in r.json()

def test_chat_llm_error(monkeypatch, client):
    async def fake_post(url, payload, timeout):
        from httpx import Response, HTTPStatusError
        # simulate 500
        response = Response(500)
        raise HTTPStatusError("error", request=None, response=response)

    monkeypatch.setattr("gateway_service.app._post_json", fake_post)

    r = client.post("/chat", json={"message": "hi"})
    assert r.status_code == 500

def test_suggest_success(monkeypatch, client):
    # Mock scraper and verifier
    async def fake_get(url, params, timeout):
        return {"items": [{"city": "X", "country": "Y", "score": 1.0, "top_spots": []}]}

    async def fake_post(url, payload, timeout):
        # simulate verification success
        return {"ok": True, "issues": []}

    monkeypatch.setattr("gateway_service.app._get_json", fake_get)
    monkeypatch.setattr("gateway_service.app._post_json", fake_post)

    r = client.get("/travel/suggest", params={"query": "test"})
    assert r.status_code == 200
    data = r.json()
    assert "items" in data
    assert data["items"][0]["city"] == "X"

def test_suggest_verify_fails(monkeypatch, client):
    async def fake_get(url, params, timeout):
        return {"items": []}

    async def fake_post(url, payload, timeout):
        raise Exception("verify service down")

    monkeypatch.setattr("gateway_service.app._get_json", fake_get)
    monkeypatch.setattr("gateway_service.app._post_json", fake_post)

    r = client.get("/travel/suggest", params={"query": "anything"})
    assert r.status_code == 200
    assert r.json()["items"] == []
