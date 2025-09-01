# scraper_service/scrapers/base.py

from abc import ABC, abstractmethod
from typing import List, Dict
from common.schemas import CompareRequest, HotelOption

class ScraperInterface(ABC):
    @abstractmethod
    def compare_prices(self, request: CompareRequest) -> List[HotelOption]:
        raise NotImplementedError

class BaseScraper(ScraperInterface):
    name: str = "base"

    @abstractmethod
    def suggest(self, query: str) -> List[Dict]:
        """Return list[ { city, country, score, top_spots: [str, ...] } ]"""
        raise NotImplementedError

def _score_match(text: str, query: str) -> float:
    t = text.lower()
    q = query.lower()
    if q == t:
        return 1.0
    if q in t:
        return 0.6
    return 0.0

