# modular/tests/test_my_scraper_suggest.py

import types
import pytest
try:
    from modular.scraper_service.scrapers.my_scraper import MyScraper
except ModuleNotFoundError:
    from scraper_service.scrapers.my_scraper import MyScraper

class FakePage:
    class FakeLocator:
        def __init__(self, texts): self._texts = texts
        def all_inner_texts(self): return self._texts
    def locator(self, _): return FakePage.FakeLocator(["Goa", "Goa Beach", "Delhi"])

def test_my_scraper_suggest_returns_scored_items(monkeypatch):
    # Bypass Playwright by replacing the decorator-wrapped method body
    original = MyScraper.suggest

    def fake_with_browser(fn):
        # return the function unchanged (no browser)
        return fn

    monkeypatch.setattr("scraper_service.utils.playwright_helpers.with_browser", fake_with_browser)
    monkeypatch.setattr("scraper_service.scrapers.my_scraper.MyScraper.suggest", original.__wrapped__, raising=False)

    scraper = MyScraper()
    # Call the underlying function signature: (page, query)
    items = scraper.suggest(FakePage(), "Goa")
    assert items and all("city" in i and "score" in i for i in items)
    # Exact match should have highest score (1.0) ahead of partials (0.6)
    scores = {i["city"]: i["score"] for i in items}
    assert scores["Goa"] >= 1.0
    assert scores["Goa Beach"] == pytest.approx(0.6, rel=0, abs=1e-9)
