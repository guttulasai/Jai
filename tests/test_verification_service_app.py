# modular/tests/test_verification_service_app.py

import pytest
from fastapi.testclient import TestClient
from verification_service.app import app
from verification_service.config import settings

client = TestClient(app)
API_HEADERS = {"x-api-key": settings.INTERNAL_API_KEY}

def test_health_endpoint():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

@pytest.mark.parametrize("kind,data,expected_ok", [
    ("chat_reply", {"reply": "valid reply"}, True),
    ("suggest_response", {"items": [{"city": "X", "score": 1.0, "top_spots": []}]}, True),
    ("unknown_kind", {}, False),
])
def test_verify_endpoint(client, api_headers, kind, data, expected_ok):
    r = client.post(
        "/verify",
        json={"kind": kind, "data": data},
        headers=api_headers
    )
    assert r.status_code == 200
    assert r.json()["ok"] == expected_ok

def test_verify_requires_api_key(client):
    """Ensure missing API key is rejected."""
    r = client.post("/verify", json={"kind": "chat_reply", "data": {"reply": "ok"}})
    assert r.status_code in (401, 403)
