# modular/scraper_service/scrapers/goibibo/flights.py

from typing import List
try:
    from modular.scraper_service.scrapers.base import ScraperInterface
    from modular.common.schemas import FlightCompareRequest, FlightOption
except ModuleNotFoundError:
    from scraper_service.scrapers.base import ScraperInterface
    from common.schemas import FlightCompareRequest, FlightOption


class GoibiboFlightsScraper(ScraperInterface):
    source = "Goibibo"

    def compare_flights(self, request: FlightCompareRequest) -> List[FlightOption]:
        return [
            FlightOption(
                airline="Stub Goibibo Airline",
                price=222.0,
                source=self.source,
                link="http://goibibo.com/example-flight"
            )
        ]


if __name__ == "__main__":
    req = FlightCompareRequest(
        origin="DEL",
        destination="BOM",
        date="2025-12-01",
        passengers=1
    )
    scraper = GoibiboFlightsScraper()
    for flight in scraper.compare_flights(req):
        print(flight)
