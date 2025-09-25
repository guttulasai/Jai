# scraper_service/scrapers/my_scraper.py

from typing import List, Dict
try:
    from modular.scraper_service.scrapers.base import BaseScraper, _score_match
except ModuleNotFoundError:
    from modular.scraper_service.scrapers.base import BaseScraper, _score_match
try:
    from modular.scraper_service.utils.playwright_helpers import with_browser, safe_texts
except ModuleNotFoundError:
    from scraper_service.utils.playwright_helpers import with_browser, safe_texts

try:
    from modular.common.utils.perf import time_block
except ModuleNotFoundError:
    from common.utils.perf import time_block

class MyScraper(BaseScraper):
    name = "my_scraper"

    @with_browser
    def suggest(self, page, query: str) -> List[Dict]:
        with time_block(f"{self.name}:suggest total"):
            page.goto(f"https://example.com/search?q={query}")
            results = safe_texts(page, ".result")
            return [
                {
                    "city": r,
                    "country": "Unknown",
                    "score": _score_match(r, query),
                    "top_spots": []
                }
                for r in results
            ]
