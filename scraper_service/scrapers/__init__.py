# modular/scraper_service/scrapers/__init__.py

import os
import logging

try:
    from modular.common.schemas import HotelOption, FlightOption
except ModuleNotFoundError:
    from common.schemas import HotelOption, FlightOption

from ..config import settings

# Import refactored scrapers
from .agoda import AgodaHotelsScraper, AgodaFlightsScraper
from .booking import BookingHotelsScraper, BookingFlightsScraper
from .goibibo import GoibiboHotelsScraper, GoibiboFlightsScraper
from .makemytrip import MakeMyTripHotelsScraper, MakeMyTripFlightsScraper

# Determine whether to run in stub mode:
#  • settings.TEST_MODE == True  → always stub
#  • settings.USE_LIVE_SCRAPERS == 0 → stub
# Otherwise run real scrapers.
USE_STUBS = settings.TEST_MODE or settings.USE_LIVE_SCRAPERS == 0

# Separate lists of scraper classes
HOTEL_SCRAPER_CLASSES = [
    AgodaHotelsScraper,
    BookingHotelsScraper,
    GoibiboHotelsScraper,
    MakeMyTripHotelsScraper,
]

FLIGHT_SCRAPER_CLASSES = [
    AgodaFlightsScraper,
    BookingFlightsScraper,
    GoibiboFlightsScraper,
    MakeMyTripFlightsScraper,
]

# Helper factories for stubs
def _make_compare_hotels(name: str):
    def compare(self, request):
        return [
            HotelOption(
                name=f"{name}-stub-hotel",
                price="0",
                source=name,
                rating="0.0",
                link="http://stub",
            )
        ]
    return compare

def _make_compare_flights(name: str):
    def compare(self, request):
        return [
            FlightOption(
                airline=f"{name}-stub-airline",
                price="0",
                source=name,
                link="http://stub",
            )
        ]
    return compare

def _make_suggest():
    def suggest(self, query):
        return [
            {
                "city": "DummyCity",
                "country": "",
                "score": 1.0,
                "top_spots": ["SpotA", "SpotB"],
            }
        ]
    return suggest

# Instantiate and patch hotel scrapers
HOTEL_SCRAPERS = []
for cls in HOTEL_SCRAPER_CLASSES:
    name = getattr(cls, "source", cls.__name__.lower())
    if USE_STUBS:
        logging.getLogger("uvicorn").debug(
            f"Stubbing hotel scraper {cls.__name__} (mode=TEST/STUB)"
        )
        cls.compare_prices = _make_compare_hotels(name)
        cls.suggest = _make_suggest()
    else:
        logging.getLogger("uvicorn").debug(f"Enabling live hotel scraper {cls.__name__}")
    HOTEL_SCRAPERS.append(cls())

# Instantiate and patch flight scrapers
FLIGHT_SCRAPERS = []
for cls in FLIGHT_SCRAPER_CLASSES:
    name = getattr(cls, "source", cls.__name__.lower())
    if USE_STUBS:
        logging.getLogger("uvicorn").debug(
            f"Stubbing flight scraper {cls.__name__} (mode=TEST/STUB)"
        )
        cls.compare_flights = _make_compare_flights(name)
        cls.suggest = _make_suggest()
    else:
        logging.getLogger("uvicorn").debug(f"Enabling live flight scraper {cls.__name__}")
    FLIGHT_SCRAPERS.append(cls())

# Unified list if needed
SCRAPERS = HOTEL_SCRAPERS + FLIGHT_SCRAPERS

# Optional heavy scraper (requires Playwright). Enable with PLAYWRIGHT_ENABLED=1
if os.getenv("PLAYWRIGHT_ENABLED") == "1":
    from .my_scraper import MyScraper

    if USE_STUBS:
        MyScraper.compare_prices = _make_compare_hotels("my_scraper")
        MyScraper.suggest = _make_suggest()
    else:
        logging.getLogger("uvicorn").debug("Enabling live Playwright scraper MyScraper")

    HOTEL_SCRAPERS.insert(0, MyScraper())
    SCRAPERS.insert(0, MyScraper())
