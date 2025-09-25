# tests/test_scraper_service_app.py

import pytest
from fastapi.testclient import TestClient
try:
    from modular.scraper_service.app import app, SCRAPERS
except ModuleNotFoundError:
    from scraper_service.app import app, SCRAPERS

try:
    from modular.common.schemas import SuggestResponse, Suggestion, HealthResponse
except ModuleNotFoundError:
    from common.schemas import SuggestResponse, Suggestion, HealthResponse

@pytest.fixture
def client():
    return TestClient(app)

def test_health_scraper(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

def test_suggest_merging_logic(client):
    # Pick a query you know matches _DATA in agoda and goibibo
    r = client.get("/suggest", params={"query": "Mumbai"})
    assert r.status_code == 200
    data = r.json()
    assert "items" in data
    # Should return SuggestResponse
    resp = SuggestResponse(**data)
    assert all(isinstance(item, Suggestion) for item in resp.items)

def test_suggest_no_query(client):
    r = client.get("/suggest")
    assert r.status_code == 422  # missing required query

def test_suggest_response_contains_meta(client):
    r = client.get("/suggest", params={"query": "X"})
    data = r.json()
    assert "meta" in data
    assert data["meta"]["source"] == "scrapers"
    # rudimentary timestamp check
    assert data["meta"]["fetched_at"].endswith("Z") or "T" in data["meta"]["fetched_at"]
