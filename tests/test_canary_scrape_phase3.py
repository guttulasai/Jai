# modular/tests/test_canary_scrape_phase3.py

import types
try:
    from modular.scraper_service.tools import canary_scrape
except ModuleNotFoundError:
    from scraper_service.tools import canary_scrape

def test_canary_scrape_runs(monkeypatch):
    # Mock compare_prices to avoid live scraping
    def fake_compare_prices(req):
        return types.SimpleNamespace(success=True, results=[1, 2], failures=[])
    monkeypatch.setattr(canary_scrape.compare, "compare_prices", fake_compare_prices)

    canary_scrape.main()  # Should run without exceptions
