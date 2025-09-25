# modular/scraper_service/aggregator.py

from typing import List, Literal, Dict
from collections import defaultdict

try:
    from modular.common.schemas import HotelOption, FlightOption
except ModuleNotFoundError:
    from common.schemas import HotelOption, FlightOption


class Aggregator:
    def __init__(self, hotel_scrapers: List, flight_scrapers: List):
        self.hotel_scrapers = hotel_scrapers
        self.flight_scrapers = flight_scrapers

    def get_hotels(self, req, sort_by: Literal["cost", "relevance"] = "cost") -> List[HotelOption]:
        all_results = []
        for scraper in self.hotel_scrapers:
            try:
                results = scraper.compare_prices(req)
                all_results.extend(results)
            except Exception as e:
                print(f"[ERROR] {scraper.name} failed: {e}")
        return self._rank_hotels(all_results, sort_by)

    def get_flights(self, req, sort_by: Literal["cost"] = "cost") -> List[FlightOption]:
        all_results = []
        for scraper in self.flight_scrapers:
            try:
                results = scraper.compare_flights(req)
                all_results.extend(results)
            except Exception as e:
                print(f"[ERROR] {scraper.name} failed: {e}")
        return self._rank_flights(all_results, sort_by)

    def _rank_hotels(self, hotels: List[HotelOption], sort_by: str) -> List[HotelOption]:
        if sort_by == "cost":
            return sorted(hotels, key=lambda h: h.price or float("inf"))
        elif sort_by == "relevance":
            return sorted(hotels, key=lambda h: (-(h.rating or 0), h.price or float("inf")))
        return hotels

    def _rank_flights(self, flights: List[FlightOption], sort_by: str) -> List[FlightOption]:
        if sort_by == "cost":
            return sorted(flights, key=lambda f: f.price or float("inf"))
        return flights

    # -------------------------
    # Grouping helpers
    # -------------------------
    def group_hotels_by_name(self, hotels: List[HotelOption]) -> Dict[str, List[HotelOption]]:
        """
        Groups hotels by normalized name (case-insensitive).
        Keeps ALL offers, even if price is the same across sites.
        """
        groups = defaultdict(list)
        for h in hotels:
            key = h.name.strip().lower()
            groups[key].append(h)
        return groups

    def group_flights_by_airline(self, flights: List[FlightOption]) -> Dict[str, List[FlightOption]]:
        """
        Groups flights by normalized airline name.
        Keeps ALL offers, even if price is the same across sites.
        """
        groups = defaultdict(list)
        for f in flights:
            key = f.airline.strip().lower()
            groups[key].append(f)
        return groups
