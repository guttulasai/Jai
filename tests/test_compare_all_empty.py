# modular/tests/test_compare_all_empty.py

try:
    from modular.scraper_service import compare
except ModuleNotFoundError:
    from scraper_service import compare

try:
    from modular.common.schemas import CompareRequest, CompareResponse
except ModuleNotFoundError:
    from common.schemas import CompareRequest, CompareResponse
import pytest

class EmptyScraper:
    name = "Empty"
    def compare_prices(self, request): return []

def test_compare_success_false_when_all_empty(monkeypatch):
    monkeypatch.setattr(compare, "SCRAPERS", [EmptyScraper(), EmptyScraper()])
    req = CompareRequest(location="X", checkin="2025-01-01", checkout="2025-01-02", guests=1)
    resp = compare.compare_prices(req)
    assert isinstance(resp, CompareResponse)
    assert resp.success is False
    assert resp.results == []
