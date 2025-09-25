# modular/tests/test_compare_and_scrapers_stub.py

import os
import importlib
import pytest
try:
    from modular.common.schemas import CompareRequest, HotelOption, CompareResponse, Suggestion
except ModuleNotFoundError:
    from common.schemas import CompareRequest, HotelOption, CompareResponse, Suggestion

try:
    from modular.scraper_service.app import merge_suggestions
except ModuleNotFoundError:
    from scraper_service.app import merge_suggestions

@pytest.fixture
def sample_request():
    return CompareRequest(
        location="Test City",
        checkin="2025-09-01",
        checkout="2025-09-05",
        guests=2
    )

def test_compare_prices_stub_mode(sample_request, monkeypatch):
    # Force stub mode
    monkeypatch.setenv("USE_LIVE_SCRAPERS", os.getenv("USE_LIVE_SCRAPERS", "0"))
    # Reload compare module so it picks up env var
    from scraper_service import compare
    importlib.reload(compare)

    resp = compare.compare_prices(sample_request)

    assert isinstance(resp, CompareResponse)
    assert resp.success is True
    # Should have at least one result per stub scraper
    assert len(resp.results) >= 1
    assert all(isinstance(h, HotelOption) for h in resp.results)
    # All sources should be non-empty strings
    assert all(h.source for h in resp.results)

@pytest.mark.parametrize("scraper_module", [
    "scraper_service.scrapers.agoda",
    "scraper_service.scrapers.booking",
    "scraper_service.scrapers.goibibo",
    "scraper_service.scrapers.makemytrip",
])
def test_individual_scraper_stub_output(scraper_module, sample_request, monkeypatch):
    # Force stub mode
    monkeypatch.setenv("USE_LIVE_SCRAPERS", os.getenv("USE_LIVE_SCRAPERS", "0"))
    mod = importlib.import_module(scraper_module)
    # Each scraper class is the only class in its module that subclasses ScraperInterface
    scraper_classes = [
        cls for name, cls in mod.__dict__.items()
        if isinstance(cls, type) and cls.__name__.endswith("Scraper")
    ]
    assert scraper_classes, f"No scraper class found in {scraper_module}"
    scraper = scraper_classes[0]()
    results = scraper.compare_prices(sample_request)
    assert isinstance(results, list)
    assert all(isinstance(h, HotelOption) for h in results)
    # Stub should return at least one hotel
    assert results, f"{scraper_module} returned no results in stub mode"

def test_suggest_merging_and_deduplication():
    # Two scrapers return overlapping city/country with different scores and top_spots
    scraper1_results = [
        {"city": "Paris", "country": "France", "score": 1.0, "top_spots": ["Eiffel Tower", "Louvre"]},
        {"city": "Berlin", "country": "Germany", "score": 0.8, "top_spots": ["Brandenburg Gate"]},
    ]
    scraper2_results = [
        {"city": "Paris", "country": "France", "score": 0.6, "top_spots": ["Notre Dame", "Louvre"]},
        {"city": "Rome", "country": "Italy", "score": 0.9, "top_spots": ["Colosseum"]},
    ]

    merged = merge_suggestions(scraper1_results, scraper2_results)

    # Convert to dict for easier assertions
    merged_dict = {(s.city, s.country): s for s in merged}

    # Paris should be merged: score = 1.0 + 0.6*0.5 = 1.3, top_spots deduped and capped at 5
    paris = merged_dict[("Paris", "France")]
    assert isinstance(paris, Suggestion)
    assert paris.score == 1.3
    assert paris.top_spots == ["Eiffel Tower", "Louvre", "Notre Dame"]

    # Berlin should be untouched
    berlin = merged_dict[("Berlin", "Germany")]
    assert berlin.score == 0.8
    assert berlin.top_spots == ["Brandenburg Gate"]

    # Rome should be untouched
    rome = merged_dict[("Rome", "Italy")]
    assert rome.score == 0.9
    assert rome.top_spots == ["Colosseum"]

    # Ensure sorting by score descending
    scores = [s.score for s in merged]
    assert scores == sorted(scores, reverse=True)

def test_compare_prices_endpoint_stub(monkeypatch):
    """Integration test for the /compare_prices endpoint with a stubbed orchestrator."""
    from fastapi.testclient import TestClient
    from common.schemas import CompareResponse
    app_mod = importlib.import_module("scraper_service.app")

    # Prepare a fake orchestrator result
    fake_result = CompareResponse(
        results=[
            {
                "service": "Agoda",
                "price": 100.0,
                "currency": "USD",
                "url": "https://example.com/agoda"
            },
            {
                "service": "Goibibo",
                "price": 95.0,
                "currency": "USD",
                "url": "https://example.com/goibibo"
            }
        ]
    )

    # Patch orchestrate_compare to return our fake result
    monkeypatch.setattr(app_mod, "orchestrate_compare", lambda req: fake_result)

    client = TestClient(app_mod.app)

    # Build a minimal valid CompareRequest payload
    payload = {
    "location": "Hyderabad",
    "checkin": "2025-09-01",
    "checkout": "2025-09-05",
    "guests": 2
    }   


    resp = client.post("/compare_prices", json=payload)
    assert resp.status_code == 200

    data = resp.json()
    compare_resp = CompareResponse(**data)
    assert len(compare_resp.results) == 2
    assert compare_resp.results[0].service == "Agoda"
    assert compare_resp.results[1].service == "Goibibo"

def test_compare_prices_invalid_payload_returns_422(client):
    # Missing required field(s) or wrong shape
    bad_payload = {"origin": "DEL"}  # intentionally incomplete

    resp = client.post("/compare_prices", json=bad_payload)

    assert resp.status_code == 422
    body = resp.json()
    assert "detail" in body
    assert isinstance(body["detail"], list)
    assert any(
        "destination" in err.get("loc", []) or "destination" in err.get("msg", "")
        for err in body["detail"]
    )
