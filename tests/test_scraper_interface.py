# modular/tests/test_scraper_interface.py

from scraper_service.scrapers.base import ScraperInterface
from common.schemas import CompareRequest
import pytest

class DummyScraper(ScraperInterface):
    def compare_prices(self, request: CompareRequest):
        return []

def test_scraper_interface_contract(sample_request):
    scraper = DummyScraper()
    results = scraper.compare_prices(sample_request)

    assert isinstance(results, list)
    assert results == []

