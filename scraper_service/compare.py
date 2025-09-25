# scraper_service/compare.py

import sys
from typing import List
from modular.common.schemas import CompareRequest, CompareResponse, HotelOption
from modular.common.utils.perf import time_block

# Import hotel scrapers from the unified registry
try:
    from modular.scraper_service.scrapers import HOTEL_SCRAPERS
except ModuleNotFoundError:
    from scraper_service.scrapers import HOTEL_SCRAPERS


# -------------------------------------------------------------------
# Core orchestration
# -------------------------------------------------------------------

def compare_prices(request: CompareRequest) -> CompareResponse:
    """
    Orchestrate all hotel scrapers; return HotelOption instances.
    """
    results: List[HotelOption] = []
    success = False

    with time_block("compare_prices total"):
        for scraper in HOTEL_SCRAPERS:
            scraper_name = getattr(scraper, "source", scraper.__class__.__name__)
            try:
                with time_block(f"scraper:{scraper_name}"):
                    hotels = scraper.compare_prices(request)
                if hotels:
                    results.extend(hotels)
                    success = True
            except Exception as e:
                print(f"[compare_prices] {scraper_name} failed: {e}")

    return CompareResponse(success=success, results=results)


# -------------------------------------------------------------------
# CLI runner for quick tests
# -------------------------------------------------------------------

if __name__ == "__main__":
    if len(sys.argv) < 5:
        print(
            "Usage: python -m scraper_service.compare <location> <checkin> "
            "<checkout> <guests>"
        )
        sys.exit(1)

    location, checkin, checkout, guests = sys.argv[1:5]
    req = CompareRequest(
        location=location,
        checkin=checkin,
        checkout=checkout,
        guests=int(guests),
    )

    resp = compare_prices(req)
    print(f"\nSuccess: {resp.success}")
    for hotel in resp.results:
        print(f"- {hotel.service} | {hotel.price} {hotel.currency} | Link: {hotel.url}")
