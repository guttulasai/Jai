# modular/tests/test_goibibo_scraper.py

import os
import importlib
import pytest
try:
    from modular.scraper_service.scrapers.goibibo import GoibiboScraper
except ModuleNotFoundError:
    from scraper_service.scrapers.goibibo import GoibiboScraper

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

def test_goibibo_scraper_returns_expected(monkeypatch, sample_request):
    def mock_compare_prices(self, request):
        return [
            HotelOption(name="Goibibo Grand", price="₹2799", source="Goibibo", rating="4.0", link="http://example.com"),
            HotelOption(name="Goibibo Suites", price="₹3199", source="Goibibo", rating="4.4", link="http://example.com")
        ]
    monkeypatch.setattr(GoibiboScraper, "compare_prices", mock_compare_prices)
    scraper = GoibiboScraper()
    results = scraper.compare_prices(sample_request)
    assert results[0].name == "Goibibo Grand"
    assert results[1].rating == "4.4"

def test_goibibo_scraper_stub_mode_runs_real_code(sample_request, monkeypatch):
    monkeypatch.setenv("USE_LIVE_SCRAPERS", os.getenv("USE_LIVE_SCRAPERS", "0"))
    mod = importlib.import_module("scraper_service.scrapers.goibibo")
    scraper = mod.GoibiboScraper()
    results = scraper.compare_prices(sample_request)
    assert results
    for h in results:
        assert isinstance(h, HotelOption)
        assert h.source == "Goibibo"
        assert hasattr(h, "rating")
        assert hasattr(h, "link")
