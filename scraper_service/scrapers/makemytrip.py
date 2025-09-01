# scraper_service/scrapers/makemytrip.py

import os
import urllib.parse
import re
from typing import List, Dict
from .base import BaseScraper
from common.schemas import HotelOption, CompareRequest
from scraper_service.utils.playwright_helpers import with_browser, safe_texts
from scraper_service.selector_loader import get_selectors, get_search_url_pattern


class MakeMyTripScraper(BaseScraper):
    name = "makemytrip"

    def suggest(self, query: str) -> List[Dict]:
        # Keep your static _DATA or replace with live autocomplete scraping
        return []

    @with_browser
    def compare_prices(self, page, request: CompareRequest) -> List[HotelOption]:
        """
        Compare hotel prices on MakeMyTrip using selectors and URL patterns
        from selectors.json via selector_loader.
        """
        # Load selectors and URL pattern from central config
        sel = get_selectors(self.name)
        url_pat = get_search_url_pattern(self.name)

        # Build MakeMyTrip search URL from pattern
        url = url_pat.format(
            location=urllib.parse.quote_plus(request.location),
            checkin=request.checkin,
            checkout=request.checkout,
            guests=request.guests,
            rooms=1
        )

        # Debug flags (optional logging)
        headless = os.getenv("HEADLESS", "1") == "1"
        slowmo = int(os.getenv("SLOWMO", "0"))
        if not headless:
            print(f"[MakeMyTripScraper] Running in headful mode with slowmo={slowmo}ms")

        # Navigate and scrape
        page.goto(url, timeout=60000)
        page.wait_for_selector(sel["hotel_name"], timeout=30000)

        names = safe_texts(page, sel["hotel_name"])
        prices = safe_texts(page, sel["price"])
        ratings = safe_texts(page, sel.get("rating") or "")

        hotels: List[HotelOption] = []
        for i, name in enumerate(names):
            price = prices[i] if i < len(prices) else ""
            rating = ratings[i] if i < len(ratings) else None

            # Clean price text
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
