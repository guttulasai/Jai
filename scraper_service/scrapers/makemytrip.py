# scraper_service/scrapers/makemytrip.py

import os
import urllib.parse
import re
from typing import List, Dict
from .base import BaseScraper
try:
    from modular.common.schemas import HotelOption, CompareRequest
except ModuleNotFoundError:
    from common.schemas import HotelOption, CompareRequest

try:
    from modular.scraper_service.utils.playwright_helpers import with_browser, safe_texts
except ModuleNotFoundError:
    from scraper_service.utils.playwright_helpers import with_browser, safe_texts

try:
    from modular.scraper_service.selector_loader import get_selectors, get_search_url_pattern
except ModuleNotFoundError:
    from scraper_service.selector_loader import get_selectors, get_search_url_pattern

try:
    from modular.common.utils.perf import time_block
except ModuleNotFoundError:
    from common.utils.perf import time_block

class MakeMyTripScraper(BaseScraper):
    name = "makemytrip"

    @with_browser
    def suggest(self, page, query: str) -> List[Dict]:
        with time_block(f"{self.name}:suggest total"):
            sel = get_selectors(self.name)
            headless = os.getenv("HEADLESS", "1") == "1"
            slowmo = int(os.getenv("SLOWMO", "0"))
            if not headless:
                print(f"[MakeMyTripScraper] Running in headful mode with slowmo={slowmo}ms")

            page.goto("https://www.makemytrip.com", timeout=60000)
            try:
                page.wait_for_selector(sel["search_box"], timeout=10000)
            except Exception:
                print(f"[MakeMyTripScraper] Search box not found: {sel.get('search_box')}")
                return []

            page.fill(sel["search_box"], query)
            try:
                page.wait_for_selector(sel["suggestion_item"], timeout=10000)
            except Exception:
                print(f"[MakeMyTripScraper] Suggestion dropdown not found for query={query}")
                return []

            suggestions = []
            for el in page.query_selector_all(sel["suggestion_item"]):
                city_text = el.query_selector(sel.get("city", "")).inner_text().strip() if sel.get("city") else ""
                country_text = el.query_selector(sel.get("country", "")).inner_text().strip() if sel.get("country") else ""
                if city_text:
                    suggestions.append({
                        "city": city_text,
                        "country": country_text,
                        "score": 1.0,
                        "top_spots": []
                    })
            return suggestions

    @with_browser
    def compare_prices(self, page, request: CompareRequest) -> List[HotelOption]:
        with time_block(f"{self.name}:compare_prices total"):
            sel = get_selectors(self.name)
            url_pat = get_search_url_pattern(self.name)

            url = url_pat.format(
                location=urllib.parse.quote_plus(request.location),
                checkin=request.checkin,
                checkout=request.checkout,
                guests=request.guests,
                rooms=1
            )

            headless = os.getenv("HEADLESS", "1") == "1"
            slowmo = int(os.getenv("SLOWMO", "0"))
            if not headless:
                print(f"[MakeMyTripScraper] Running in headful mode with slowmo={slowmo}ms")

            with time_block(f"{self.name}:navigate"):
                page.goto(url, timeout=60000)
                page.wait_for_selector(sel["hotel_name"], timeout=30000)

            with time_block(f"{self.name}:extract_texts"):
                names = safe_texts(page, sel["hotel_name"])
                prices = safe_texts(page, sel["price"])
                ratings = safe_texts(page, sel.get("rating") or "")

            hotels: List[HotelOption] = []
            for i, name in enumerate(names):
                price = prices[i] if i < len(prices) else ""
                rating = ratings[i] if i < len(ratings) else None
                price_clean = re.sub(r"[^\d₹$.,]", "", price).strip()
                hotels.append(
                    HotelOption(
                        name=name.strip(),
                        price=price_clean,
                        source="MakeMyTrip",
                        rating=rating.strip() if rating else None,
                        link=page.url
                    )
                )

            return hotels