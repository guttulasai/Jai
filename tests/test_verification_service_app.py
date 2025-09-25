# tests/test_verification_service_app.py

"""
Verification Service API tests.

These tests validate:
- The /health endpoint returns a 200 and expected status payload.
- The /verify endpoint accepts known `kind` values and payload shapes,
  returning `ok: true` for valid data and `ok: false` for unsupported kinds.
- Requests without the required internal API key are rejected.
- Malformed payloads (missing required keys) are handled gracefully.

All dependencies (client, headers) are injected via pytest fixtures for
clarity and reproducibility. This makes it easy for new contributors to
extend or debug tests without hunting for hidden globals.
"""

import pytest
from fastapi.testclient import TestClient
try:
    from modular.verification_service.app import app
except ModuleNotFoundError:
    from verification_service.app import app

try:
    from modular.verification_service.config import settings
except ModuleNotFoundError:
    from verification_service.config import settings


@pytest.fixture
def client():
    """FastAPI test client for the verification service."""
    return TestClient(app)


@pytest.fixture
def api_headers():
    """Headers containing the internal API key for /verify calls."""
    return {"x-api-key": settings.INTERNAL_API_KEY}


def test_health_endpoint(client):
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


def test_verify_rejects_malformed_payload(client, api_headers):
    """
    Ensure payloads missing required keys are rejected.
    This protects against silent acceptance of bad data.
    """
    # Missing 'data' key
    r = client.post("/verify", json={"kind": "chat_reply"}, headers=api_headers)
    assert r.status_code == 422 or r.json().get("ok") is False

    # Missing 'kind' key
    r = client.post("/verify", json={"data": {"reply": "ok"}}, headers=api_headers)
    assert r.status_code == 422 or r.json().get("ok") is False
