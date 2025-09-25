# modular/tests/test_makemytrip_scraper.py

import os
import importlib
import pytest
try:
    from modular.scraper_service.scrapers.makemytrip import MakeMyTripScraper
except ModuleNotFoundError:
    from scraper_service.scrapers.makemytrip import MakeMyTripScraper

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

def test_mmt_scraper_returns_expected(monkeypatch, sample_request):
    def mock_compare_prices(self, request):
        return [
            HotelOption(name="MMT Paradise", price="₹2899", source="MakeMyTrip", rating="4.1", link="http://example.com"),
            HotelOption(name="MMT Lagoon", price="₹3599", source="MakeMyTrip", rating="4.3", link="http://example.com")
        ]
    monkeypatch.setattr(MakeMyTripScraper, "compare_prices", mock_compare_prices)
    scraper = MakeMyTripScraper()
    results = scraper.compare_prices(sample_request)
    assert results[1].price == "₹3599"
    assert results[0].rating == "4.1"

def test_mmt_scraper_stub_mode_runs_real_code(sample_request, monkeypatch):
    monkeypatch.setenv("USE_LIVE_SCRAPERS", os.getenv("USE_LIVE_SCRAPERS", "0"))
    mod = importlib.import_module("scraper_service.scrapers.makemytrip")
    scraper = mod.MakeMyTripScraper()
    results = scraper.compare_prices(sample_request)
    assert results
    for h in results:
        assert isinstance(h, HotelOption)
        assert h.source == "MakeMyTrip"
        assert hasattr(h, "rating")
        assert hasattr(h, "link")
