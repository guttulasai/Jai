# modular/scraper_service/scrapers/makemytrip_flights.py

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

class MakeMyTripFlightsScraper(ScraperInterface):
    name = "MakeMyTripFlights"

    @with_browser
    def compare_flights(self, page, request: FlightCompareRequest) -> List[FlightOption]:
        origin = request.origin
        destination = request.destination
        travel_date = request.date.strftime("%Y-%m-%d")
        passengers = request.passengers

        logging.info(f"[{self.name}] Searching flights {origin} → {destination} on {travel_date}")

        # 1. Go to MakeMyTrip flights page
        page.goto("https://www.makemytrip.com/flights/", timeout=60000)

        # Close any popups
        try:
            page.click(".close", timeout=2000)
        except:
            pass

        # 2. Fill in origin
        page.click("label[for='fromCity']")
        page.fill("input[placeholder='From']", origin)
        page.keyboard.press("Enter")

        # 3. Fill in destination
        page.click("label[for='toCity']")
        page.fill("input[placeholder='To']", destination)
        page.keyboard.press("Enter")

        # 4. Select date
        page.click("label[for='departure']")
        page.click(f"div[aria-label='{travel_date}']")

        # 5. Passengers (if supported)
        # page.click("selector-for-passenger-dropdown")
        # page.select_option("selector-for-passenger-count", str(passengers))

        # 6. Search
        page.click("a.primaryBtn")

        # 7. Wait for results
        page.wait_for_selector(".listingCard", timeout=60000)

        # 8. Extract results
        flights: List[FlightOption] = []
        cards = page.query_selector_all(".listingCard")
        for card in cards:
            airline = card.query_selector(".airlineName").inner_text().strip()
            price = card.query_selector(".priceSection .price").inner_text().strip()
            link = page.url  # MMT also often doesn't have per-flight links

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
