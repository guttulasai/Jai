# scraper_service/scrapers/base.py

import os
from typing import List, Dict, Any
try:
    from modular.common.schemas import CompareRequest, HotelOption
except ModuleNotFoundError:
    from common.schemas import CompareRequest, HotelOption

def _score_match(text: str, query: str) -> float:
    """
    Fuzzy‐match a hotel name or suggestion text against the query.
    Returns 1.0 for exact match, 0.6 for substring, else 0.0.
    """
    t = text.lower()
    q = query.lower()
    if q == t:
        return 1.0
    if q in t:
        return 0.6
    return 0.0


class ScraperInterface:
    """
    Base interface for all scrapers.
    In stub mode (USE_LIVE_SCRAPERS!=1) returns a single HotelOption or suggestion.
    In live mode, subclasses must override these methods.
    """

    def compare_prices(self, request: CompareRequest) -> List[HotelOption]:
        # Stub mode: return one dummy HotelOption in the new schema shape
        if os.getenv("USE_LIVE_SCRAPERS", "1") != "1":
            return [
                HotelOption(
                    service=self.__class__.__name__,  # canonical field
                    price=0.0,                        # float, not string
                    currency="INR",                   # required field
                    url="http://stub"                 # canonical field
                )
            ]
        # Live mode: subclasses should implement
        raise NotImplementedError(f"{self.__class__.__name__}.compare_prices() is not implemented")

    def suggest(self, query: str) -> List[Dict[str, Any]]:
        # Stub mode: return one dummy suggestion
        if os.getenv("USE_LIVE_SCRAPERS", "1") != "1":
            return [
                {
                    "city": "StubCity",
                    "country": "StubCountry",
                    "score": 1.0,
                    "top_spots": ["SpotA", "SpotB"],
                }
            ]
        # Live mode: subclasses should implement
        raise NotImplementedError(f"{self.__class__.__name__}.suggest() is not implemented")


class BaseScraper(ScraperInterface):
    """
    Concrete base scraper class.
    Subclasses normally override compare_prices and suggest.
    """
    name: str = "base"
