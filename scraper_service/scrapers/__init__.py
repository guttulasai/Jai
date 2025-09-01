# scraper_service/scrapers/__init__.py

import os
from scraper_service.scrapers.agoda import AgodaScraper
from scraper_service.scrapers.goibibo import GoibiboScraper
from scraper_service.scrapers.makemytrip import MakeMyTripScraper
from .booking import BookingScraper

SCRAPERS = [AgodaScraper(), GoibiboScraper(), MakeMyTripScraper(), BookingScraper()]

# Optional heavy scraper (requires Playwright). Enable with PLAYWRIGHT_ENABLED=1
if os.getenv("PLAYWRIGHT_ENABLED") == "1":
    from scraper_service.scrapers.my_scraper import MyScraper
    SCRAPERS.insert(0, MyScraper())
