# modular/scraper_service/scrapers/makemytrip/flights.py

from typing import List
try:
    from modular.scraper_service.scrapers.base import ScraperInterface
    from modular.common.schemas import FlightCompareRequest, FlightOption
except ModuleNotFoundError:
    from scraper_service.scrapers.base import ScraperInterface
    from common.schemas import FlightCompareRequest, FlightOption


class MakeMyTripFlightsScraper(ScraperInterface):
    source = "MakeMyTrip"

    def compare_flights(self, request: FlightCompareRequest) -> List[FlightOption]:
        return [
            FlightOption(
                airline="Stub MMT Airline",
                price=444.0,
                source=self.source,
                link="http://makemytrip.com/example-flight"
            )
        ]


if __name__ == "__main__":
    req = FlightCompareRequest(
        origin="DEL",
        destination="BOM",
        date="2025-12-01",
        passengers=1
    )
    scraper = MakeMyTripFlightsScraper()
    for flight in scraper.compare_flights(req):
        print(flight)
