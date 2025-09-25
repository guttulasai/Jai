# modular/scraper_service/scrapers/booking/flights.py

from typing import List
try:
    from modular.scraper_service.scrapers.base import ScraperInterface
    from modular.common.schemas import FlightCompareRequest, FlightOption
except ModuleNotFoundError:
    from scraper_service.scrapers.base import ScraperInterface
    from common.schemas import FlightCompareRequest, FlightOption


class BookingFlightsScraper(ScraperInterface):
    source = "Booking"

    def compare_flights(self, request: FlightCompareRequest) -> List[FlightOption]:
        # Stub data for testing
        return [
            FlightOption(
                airline="Stub Airline",
                price=456.0,
                source=self.source,
                link="http://booking.com/example-flight"
            )
        ]


if __name__ == "__main__":
    req = FlightCompareRequest(
        origin="DEL",
        destination="BOM",
        date="2025-12-01",
        passengers=1
    )
    scraper = BookingFlightsScraper()
    for flight in scraper.compare_flights(req):
        print(flight)
