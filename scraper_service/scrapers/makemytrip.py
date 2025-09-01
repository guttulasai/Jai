# scraper_service/scrapers/makemytrip.py

import os
import urllib.parse
import re
from typing import List, Dict
from .base import BaseScraper
from common.schemas import HotelOption, CompareRequest
from scraper_service.utils.playwright_helpers import with_browser, safe_texts
from scraper_service.selector_loader import get_selectors, get_search_url_pattern
from modular.common.utils.perf import time_block

class MakeMyTripScraper(BaseScraper):
    name = "makemytrip"

    def suggest(self, query: str) -> List[Dict]:
        return []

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
