# modular/scraper_service/compare_flights.py

import sys
from typing import List
try:
    from modular.common.schemas import FlightCompareRequest, FlightCompareResponse, FlightOption
except ModuleNotFoundError:
    from common.schemas import FlightCompareRequest, FlightCompareResponse, FlightOption

try:
    from modular.common.utils.perf import time_block
except ModuleNotFoundError:
    from common.utils.perf import time_block

# Import flight scrapers from the unified registry
try:
    from modular.scraper_service.scrapers import FLIGHT_SCRAPERS
except ModuleNotFoundError:
    from scraper_service.scrapers import FLIGHT_SCRAPERS


# -------------------------------------------------------------------
# Core orchestration
# -------------------------------------------------------------------

def compare_flights(request: FlightCompareRequest) -> FlightCompareResponse:
    """
    Orchestrate all flight scrapers; return FlightOption instances.
    """
    results: List[FlightOption] = []
    success = False

    with time_block("compare_flights total"):
        for scraper in FLIGHT_SCRAPERS:
            scraper_name = getattr(scraper, "source", scraper.__class__.__name__)
            try:
                with time_block(f"scraper:{scraper_name}"):
                    flights = scraper.compare_flights(request)
                if flights:
                    results.extend(flights)
                    success = True
            except Exception as e:
                print(f"[compare_flights] {scraper_name} failed: {e}")

    return FlightCompareResponse(success=success, results=results)


# -------------------------------------------------------------------
# CLI runner for quick tests
# -------------------------------------------------------------------

if __name__ == "__main__":
    if len(sys.argv) < 4:
        print(
            "Usage: python -m scraper_service.compare_flights <origin> <destination> <date> [passengers]"
        )
        sys.exit(1)

    origin, destination, date = sys.argv[1:4]
    passengers = int(sys.argv[4]) if len(sys.argv) > 4 else 1

    req = FlightCompareRequest(
        origin=origin,
        destination=destination,
        date=date,
        passengers=passengers,
    )

    resp = compare_flights(req)
    print(f"\nSuccess: {resp.success}")
    for flight in resp.results:
        print(f"- {flight.airline} | {flight.price} | Source: {flight.source} | Link: {flight.link}")
