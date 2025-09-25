# tests/test_scraper_service_suggest_failures.py

import pytest
from fastapi.testclient import TestClient
try:
    import modular.scraper_service.app as app_mod
except ModuleNotFoundError:
    import scraper_service.app as app_mod

try:
    from modular.common.schemas import SuggestResponse
except ModuleNotFoundError:
    from common.schemas import SuggestResponsee

@pytest.fixture
def client():
    return TestClient(app_mod.app)

def test_suggest_with_one_scraper_failure(monkeypatch):
    # Patch SCRAPERS so first raises, second returns valid data
    class GoodScraper:
        def suggest(self, query):
            return [{"city": "X", "country": "Y", "score": 1.0, "top_spots": []}]
    class BadScraper:
        def suggest(self, query):
            raise Exception("boom")

    monkeypatch.setattr(app_mod, "SCRAPERS", [BadScraper(), GoodScraper()])

    resp = client().get("/suggest", params={"query": "test"})
    assert resp.status_code == 200
    data = SuggestResponse(**resp.json())
    assert any(item.city == "X" for item in data.items)

def test_suggest_with_all_scrapers_failing(monkeypatch):
    class BadScraper:
        def suggest(self, query):
            raise Exception("boom")
    monkeypatch.setattr(app_mod, "SCRAPERS", [BadScraper(), BadScraper()])

    resp = client().get("/suggest", params={"query": "test"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["items"] == []
