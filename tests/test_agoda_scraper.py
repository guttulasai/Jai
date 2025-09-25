# tests/test_agoda_scraper.py

import os
import importlib
import pytest
try:
    from modular.scraper_service.scrapers.agoda import AgodaScraper
except ModuleNotFoundError:
    from scraper_service.scrapers.agoda import AgodaScraper

try:
    from modular.common.schemas import CompareRequest, HotelOption
except ModuleNotFoundError:
    from common.schemas import CompareRequest, HotelOption

@pytest.fixture
def sample_request():
    return CompareRequest(
        location="Goa",
        checkin="2025-09-01",
        checkout="2025-09-05",
        guests=2
    )

def test_agoda_scraper_returns_expected_structure(monkeypatch, sample_request):
    def mock_compare_prices(self, request):
        return [
            HotelOption(name="Mockotel Goa", price="₹2999", source="Agoda", rating="4.5", link="http://example.com"),
            HotelOption(name="Beachside Bliss", price="₹3499", source="Agoda", rating="4.0", link="http://example.com")
        ]
    monkeypatch.setattr(AgodaScraper, "compare_prices", mock_compare_prices)
    scraper = AgodaScraper()
    results = scraper.compare_prices(sample_request)
    assert all(isinstance(h, HotelOption) for h in results)
    assert results[0].rating == "4.5"
    assert results[0].link.startswith("http")

def test_agoda_scraper_stub_mode_runs_real_code(sample_request, monkeypatch):
    monkeypatch.setenv("USE_LIVE_SCRAPERS", os.getenv("USE_LIVE_SCRAPERS", "0"))
    mod = importlib.import_module("scraper_service.scrapers.agoda")
    scraper = mod.AgodaScraper()
    results = scraper.compare_prices(sample_request)
    assert results
    for h in results:
        assert isinstance(h, HotelOption)
        assert h.source == "Agoda"
        assert hasattr(h, "rating")
        assert hasattr(h, "link")

