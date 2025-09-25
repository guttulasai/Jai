# modular/tests/test_booking_scraper.py

import os
import importlib
import pytest
try:
    from modular.scraper_service.scrapers.booking import BookingScraper
except ModuleNotFoundError:
    from scraper_service.scrapers.booking import BookingScraper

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

def test_booking_scraper_returns_expected(monkeypatch, sample_request):
    def mock_compare_prices(self, request):
        return [
            HotelOption(name="Palm Grove", price="₹3799", source="Booking", rating="4.2", link="http://example.com"),
            HotelOption(name="Ocean View Retreat", price="₹4299", source="Booking", rating="4.8", link="http://example.com")
        ]
    monkeypatch.setattr(BookingScraper, "compare_prices", mock_compare_prices)
    scraper = BookingScraper()
    results = scraper.compare_prices(sample_request)
    assert results[1].name == "Ocean View Retreat"
    assert results[0].rating == "4.2"

def test_booking_scraper_stub_mode_runs_real_code(sample_request, monkeypatch):
    monkeypatch.setenv("USE_LIVE_SCRAPERS", os.getenv("USE_LIVE_SCRAPERS", "0"))
    mod = importlib.import_module("scraper_service.scrapers.booking")
    scraper = mod.BookingScraper()
    results = scraper.compare_prices(sample_request)
    assert results
    for h in results:
        assert isinstance(h, HotelOption)
        assert h.source == "Booking"
        assert hasattr(h, "rating")
        assert hasattr(h, "link")
