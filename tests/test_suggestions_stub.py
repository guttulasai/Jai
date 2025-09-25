# modular/tests/test_suggestions_stub.py

import os
import importlib
import pytest
try:
    from modular.common.schemas import SuggestResponse, Suggestion
except ModuleNotFoundError:
    from common.schemas import SuggestResponse, Suggestion

@pytest.fixture
def sample_query():
    return "Test City"


def test_suggest_endpoint_stub_mode(monkeypatch, sample_query):
    # Force stub mode if your suggest logic depends on it
    monkeypatch.setenv("USE_LIVE_SCRAPERS", os.getenv("USE_LIVE_SCRAPERS", "0"))

    # Import and reload scraper_service.app to pick up env var
    app_mod = importlib.import_module("scraper_service.app")
    from fastapi.testclient import TestClient
    client = TestClient(app_mod.app)

    resp = client.get("/suggest", params={"query": sample_query})
    assert resp.status_code == 200
    data = resp.json()

    # Validate schema
    suggest_resp = SuggestResponse(**data)
    assert all(isinstance(item, Suggestion) for item in suggest_resp.items)

    # Check that each suggestion has required fields
    for item in suggest_resp.items:
        assert item.city
        assert isinstance(item.score, (int, float))
        assert isinstance(item.top_spots, list)


def test_suggest_merging_and_deduplication():
    """Directly test the merging logic via the helper function."""
    suggest_mod = importlib.import_module("scraper_service.app")

    # Fake two sources with overlapping cities
    src1 = [
        {"city": "X", "country": "Y", "score": 1.0, "top_spots": ["A"]}
    ]
    src2 = [
        {"city": "X", "country": "Y", "score": 0.8, "top_spots": ["B"]}
    ]

    merged = suggest_mod.merge_suggestions(src1, src2)

    assert isinstance(merged, list)
    assert len(merged) == 1  # deduplicated
    assert merged[0].city == "X"
    # Ensure top_spots merged
    assert set(merged[0].top_spots) >= {"A", "B"}
    # Ensure score merged correctly: 1.0 + 0.8*0.5 = 1.4 (capped at 2.0)
    assert merged[0].score == 1.4
