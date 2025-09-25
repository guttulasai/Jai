# modular/scraper_service/test_agoda_refactor.py

#!/usr/bin/env python3
"""
Smoke test for multi-source hotel + flight scrapers via Aggregator.
Runs in stub mode by default. Set USE_LIVE_SCRAPERS=1 and TEST_MODE=0 for live mode.
"""
import sys
from datetime import datetime, timedelta

try:
    from modular.common.schemas import CompareRequest
except ModuleNotFoundError:
    from common.schemas import CompareRequest
try:
    from modular.scraper_service.aggregator import Aggregator
except ModuleNotFoundError:
    from scraper_service.aggregator import Aggregator
try:
    from modular.scraper_service.scrapers.agoda.hotels import AgodaScraper
except ModuleNotFoundError:
    from scraper_service.scrapers.agoda.hotels import AgodaScraper
try:
    from modular.scraper_service.scrapers.agoda.flights import AgodaFlightsScraper
except ModuleNotFoundError:
    from scraper_service.scrapers.agoda.flights import AgodaFlightsScraper
# Initialise the aggregator with current scrapers
aggregator = Aggregator(
    hotel_scrapers=[AgodaScraper()],
    flight_scrapers=[AgodaFlightsScraper()]
)

def test_hotels():
    print("\n=== Multi-source Hotels Test (Grouped) ===")
    
    # Dates ~1 month ahead to ensure calendar navigation works
    checkin_date = (datetime.now() + timedelta(days=35)).strftime("%Y-%m-%d")
    checkout_date = (datetime.now() + timedelta(days=38)).strftime("%Y-%m-%d")
    
    req = CompareRequest(
        id="multi_hotels_test",
        location="New Delhi",
        checkin=checkin_date,
        checkout=checkout_date,
        adults=2,
        children=0,
        rooms=1,
        guests=2
    )
    
    results = aggregator.get_hotels(req, sort_by="cost")
    grouped = aggregator.group_hotels_by_name(results)

    if grouped:
        for hotel_name, offers in grouped.items():
            print(f"\n{hotel_name.title()}:")
            for offer in offers:
                print(f"  {offer.source} - {offer.price} - {offer.rating} - {offer.link}")
    else:
        print("No hotels found.")
    
    print("Test Complete.")

def test_flights():
    print("\n=== Multi-source Flights Test (Grouped) ===")
    
    travel_date = (datetime.now() + timedelta(days=21)).strftime("%Y-%m-%d")
    return_date = (datetime.now() + timedelta(days=24)).strftime("%Y-%m-%d")

    req = CompareRequest(
        id="multi_flights_test",
        origin="LHR",          # Now valid in CompareRequest
        destination="JFK",     # Now valid in CompareRequest
        checkin=travel_date,
        checkout=return_date,
        guests=1
    )

    results = aggregator.get_flights(req, sort_by="cost")
    grouped = aggregator.group_flights_by_airline(results)

    if grouped:
        for airline, offers in grouped.items():
            print(f"\n{airline.title()}:")
            for offer in offers:
                print(f"  {offer.source} - {offer.price} - {offer.link}")
    else:
        print("No flights found.")
    
    print("Test Complete.")

if __name__ == "__main__":
    if "--no-agoda" in sys.argv:
        print("Skipping Agoda test.")
    else:
        test_hotels()
        test_flights()