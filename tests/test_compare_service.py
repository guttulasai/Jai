# modular/tests/test_compare_service.py

try:
    from modular.scraper_service import compare
except ModuleNotFoundError:
    from scraper_service import compare

try:
    from modular.common.schemas import CompareRequest, HotelOption, CompareResponse
except ModuleNotFoundError:
    from common.schemas import CompareRequest, HotelOption, CompareResponse
import pytest

class MockScraperSuccess:
    name = "MockSuccess"
    def compare_prices(self, location, checkin, checkout, guests):
        return [HotelOption(name="Success Hotel", price="₹2999", source=self.name)]

class MockScraperFail:
    name = "MockFail"
    def compare_prices(self, location, checkin, checkout, guests):
        raise Exception("Simulated failure")

@pytest.fixture
def sample_request():
    return CompareRequest(
        location="Goa",
        checkin="2025-09-01",
        checkout="2025-09-05",
        guests=2
    )

def test_compare_prices_merges_results(monkeypatch, sample_request):
    monkeypatch.setattr(compare, "SCRAPERS", [MockScraperSuccess(), MockScraperFail()])

    response = compare.compare_prices(sample_request)

    assert isinstance(response, CompareResponse)
    assert response.success is True
    assert len(response.results) == 1
    assert response.results[0].name == "Success Hotel"
    assert response.results[0].source == "MockSuccess"
