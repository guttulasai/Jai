# modular/scraper_service/scrapers/goibibo_flights.py

import logging
from typing import List
try:
    from modular.common.schemas import FlightCompareRequest, FlightOption
except ModuleNotFoundError:
    from common.schemas import FlightCompareRequest, FlightOption

from .base import ScraperInterface

try:
    from modular.scraper_service.utils.playwright_helpers import with_browser
except ModuleNotFoundError:
    from scraper_service.utils.playwright_helpers import with_browser

class GoibiboFlightsScraper(ScraperInterface):
    name = "GoibiboFlights"

    @with_browser
    def compare_flights(self, page, request: FlightCompareRequest) -> List[FlightOption]:
        origin = request.origin
        destination = request.destination
        travel_date = request.date.strftime("%Y-%m-%d")
        passengers = request.passengers

        logging.info(f"[{self.name}] Searching flights {origin} → {destination} on {travel_date}")

        # 1. Go to Goibibo flights page
        page.goto("https://www.goibibo.com/flights/", timeout=60000)

        # 2. Fill in origin
        page.click("#gosuggest_inputSrc")
        page.fill("#gosuggest_inputSrc", origin)
        page.keyboard.press("Enter")

        # 3. Fill in destination
        page.click("#gosuggest_inputDest")
        page.fill("#gosuggest_inputDest", destination)
        page.keyboard.press("Enter")

        # 4. Select date
        page.click("#departureCalendar")
        page.click(f"div[aria-label='{travel_date}']")

        # 5. Passengers (if supported)
        # page.click("#pax_link_common")
        # page.select_option("selector-for-passenger-count", str(passengers))

        # 6. Search
        page.click(".searchBtn")

        # 7. Wait for results
        page.wait_for_selector(".fltHpyResults", timeout=60000)

        # 8. Extract results
        flights: List[FlightOption] = []
        cards = page.query_selector_all(".fltHpyResults .card")
        for card in cards:
            airline = card.query_selector(".airlineName").inner_text().strip()
            price = card.query_selector(".priceSection .price").inner_text().strip()
            link = page.url  # Goibibo often doesn't have per-flight links

            flights.append(
                FlightOption(
                    airline=airline,
                    price=float("".join(ch for ch in price if ch.isdigit() or ch == ".")),
                    source=self.name,
                    link=link
                )
            )

        logging.info(f"[{self.name}] Found {len(flights)} flights")
        return flights
