# modular/scraper_service/scrapers/booking/hotels.py

from typing import List
try:
    from modular.scraper_service.scrapers.base import ScraperInterface
    from modular.common.schemas import CompareRequest, HotelOption
except ModuleNotFoundError:
    from scraper_service.scrapers.base import ScraperInterface
    from common.schemas import CompareRequest, HotelOption


class BookingHotelsScraper(ScraperInterface):
    source = "Booking"

    def compare_prices(self, request: CompareRequest) -> List[HotelOption]:
        # Stub data for testing
        return [
            HotelOption(
                name="Stub Booking Hotel",
                price=123.0,
                currency="INR",
                service=self.source,
                rating="4.2",
                url="http://booking.com/example"
            )
        ]


if __name__ == "__main__":
    req = CompareRequest(
        location="Goa",
        checkin="2025-12-01",
        checkout="2025-12-05",
        guests=2
    )
    scraper = BookingHotelsScraper()
    for hotel in scraper.compare_prices(req):
        print(hotel)
