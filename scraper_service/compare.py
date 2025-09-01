# scraper_service/compare.py

import os
import sys
from typing import List
from common.schemas import CompareRequest, CompareResponse, HotelOption
from modular.common.utils.perf import time_block

# Import scrapers
from scraper_service.scrapers.agoda import AgodaScraper
from scraper_service.scrapers.booking import BookingScraper
from scraper_service.scrapers.goibibo import GoibiboScraper
from scraper_service.scrapers.makemytrip import MakeMyTripScraper

USE_LIVE = os.getenv("USE_LIVE_SCRAPERS", "0") == "1"

if USE_LIVE:
    SCRAPERS = [
        AgodaScraper(),
        BookingScraper(),
        GoibiboScraper(),
        MakeMyTripScraper(),
    ]
else:
    class StubScraper:
        def __init__(self, name):
            self.name = name
        def compare_prices(self, request: CompareRequest) -> List[HotelOption]:
            return [
                HotelOption(
                    name=f"{self.name} Test Hotel",
                    price="₹1234",
                    source=self.name,
                    rating="4.5",
                    link=f"https://{self.name.lower()}.example.com/test-hotel"
                )
            ]
    SCRAPERS = [
        StubScraper("Agoda"),
        StubScraper("Booking"),
        StubScraper("Goibibo"),
        StubScraper("MakeMyTrip"),
    ]

def compare_prices(request: CompareRequest) -> CompareResponse:
    results: List[HotelOption] = []
    success = False

    with time_block("compare_prices total"):
        for scraper in SCRAPERS:
            try:
                with time_block(f"scraper:{scraper.name if hasattr(scraper, 'name') else scraper.__class__.__name__}"):
                    hotels = scraper.compare_prices(request)
                if hotels:
                    results.extend(hotels)
                    success = True
            except Exception as e:
                print(f"[{'Live' if USE_LIVE else 'Stub'} Mode] {scraper.__class__.__name__} failed: {e}")

    return CompareResponse(success=success, results=results)

# -------------------------
# CLI runner for quick tests
# -------------------------
if __name__ == "__main__":
    if len(sys.argv) < 5:
        print("Usage: python -m scraper_service.compare <location> <checkin> <checkout> <guests> "
              "[--headful] [--slowmo MS] [--dev]")
        sys.exit(1)

    args = sys.argv[1:]
    slowmo = 0

    # Parse optional flags
    if "--slowmo" in args:
        idx = args.index("--slowmo")
        slowmo = int(args[idx + 1])
        os.environ["SLOWMO"] = str(slowmo)
        del args[idx:idx+2]

    if "--headful" in args:
        os.environ["HEADLESS"] = "0"
        args.remove("--headful")

    if "--dev" in args:
        os.environ["HEADLESS"] = "0"
        if slowmo == 0:
            slowmo = 500
            os.environ["SLOWMO"] = str(slowmo)
        args.remove("--dev")

    # Remaining positional args
    if len(args) != 4:
        print("Error: Missing required positional arguments after parsing flags.")
        sys.exit(1)

    location, checkin, checkout, guests = args
    req = CompareRequest(
        location=location,
        checkin=checkin,
        checkout=checkout,
        guests=int(guests)
    )

    resp = compare_prices(req)
    print(f"\nSuccess: {resp.success}")
    for hotel in resp.results:
        print(f"- {hotel.source}: {hotel.name} | {hotel.price} | Rating: {hotel.rating} | Link: {hotel.link}")
