# modular/scraper_service/tools/canary_scrape.py
#!/usr/bin/env python3
"""
Nightly canary scrape: runs all scrapers in live mode for a fixed query
and logs basic stats. Intended for CI/cron monitoring.
"""

import os
import logging
from datetime import date, timedelta

# Expose `compare` so tests can monkeypatch `compare.compare_prices`
from scraper_service.tools import compare
from common.schemas import CompareRequest

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("canary_scrape")

def main():
    os.environ["USE_LIVE_SCRAPERS"] = "1"
    checkin = date.today() + timedelta(days=30)
    checkout = checkin + timedelta(days=2)
    req = CompareRequest(
        location="Goa",
        checkin=checkin,
        checkout=checkout,
        guests=2
    )
    resp = compare.compare_prices(req)
    logger.info("Success: %s", resp.success)
    logger.info("Results: %d", len(resp.results))
    if resp.failures:
        logger.warning("Failures: %s", resp.failures)

if __name__ == "__main__":
    main()

