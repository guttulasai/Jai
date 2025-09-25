# tests/test_scraper_interface.py

try:
    from modular.scraper_service.scrapers.base import ScraperInterface
except ModuleNotFoundError:
    from scraper_service.scrapers.base import ScraperInterface

try:
    from modular.common.schemas import CompareRequest
except ModuleNotFoundError:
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

