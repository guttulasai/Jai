# modular/scraper_service/scrapers/makemytrip/hotels.py

from typing import List
try:
    from modular.scraper_service.scrapers.base import ScraperInterface
    from modular.common.schemas import CompareRequest, HotelOption
except ModuleNotFoundError:
    from scraper_service.scrapers.base import ScraperInterface
    from common.schemas import CompareRequest, HotelOption


class MakeMyTripHotelsScraper(ScraperInterface):
    source = "MakeMyTrip"

    def compare_prices(self, request: CompareRequest) -> List[HotelOption]:
        return [
            HotelOption(
                name="Stub MMT Hotel",
                price=333.0,
                currency="INR",
                service=self.source,
                rating="4.3",
                url="http://makemytrip.com/example-hotel"
            )
        ]


if __name__ == "__main__":
    req = CompareRequest(
        location="Goa",
        checkin="2025-12-01",
        checkout="2025-12-05",
        guests=2
    )
    scraper = MakeMyTripHotelsScraper()
    for hotel in scraper.compare_prices(req):
        print(hotel)
