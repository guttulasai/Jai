# modular/scraper_service/scrapers/booking_flights.py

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

class BookingFlightsScraper(ScraperInterface):
    name = "BookingFlights"

    @with_browser
    def compare_flights(self, page, request: FlightCompareRequest) -> List[FlightOption]:
        origin = request.origin
        destination = request.destination
        travel_date = request.date.strftime("%Y-%m-%d")
        passengers = request.passengers

        logging.info(f"[{self.name}] Searching flights {origin} → {destination} on {travel_date}")

        # 1. Go to Booking.com flights page
        page.goto("https://www.booking.com/flights", timeout=60000)

        # 2. Fill in origin
        page.click("input[name='origin']")
        page.fill("input[name='origin']", origin)
        page.keyboard.press("Enter")

        # 3. Fill in destination
        page.click("input[name='destination']")
        page.fill("input[name='destination']", destination)
        page.keyboard.press("Enter")

        # 4. Select date
        page.click("input[name='depart']")
        page.click(f"td[data-date='{travel_date}']")

        # 5. Passengers (if supported)
        # page.click("selector-for-passenger-dropdown")
        # page.select_option("selector-for-passenger-count", str(passengers))

        # 6. Search
        page.click("button[type='submit']")

        # 7. Wait for results
        page.wait_for_selector(".flight-card", timeout=60000)

        # 8. Extract results
        flights: List[FlightOption] = []
        cards = page.query_selector_all(".flight-card")
        for card in cards:
            airline = card.query_selector(".airline-name").inner_text().strip()
            price = card.query_selector(".price").inner_text().strip()
            link_el = card.query_selector("a")
            link = link_el.get_attribute("href") if link_el else None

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
