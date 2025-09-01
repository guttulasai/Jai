# modular/tools/print_scraper_urls.py

#!/usr/bin/env python3
"""
Quick helper to print formatted scraper search URLs
based on selectors.json patterns.

Usage:
    python tools/print_scraper_urls.py <location> <checkin> <checkout> <guests> [--only SCRAPER1 SCRAPER2 ...]
"""

import os
import sys
import json
import urllib.parse
from datetime import datetime

SELECTORS_PATH = os.path.join(
    os.path.dirname(os.path.dirname(__file__)),
    "scraper_service",
    "selectors.json"
)

def load_selectors():
    if not os.path.exists(SELECTORS_PATH):
        sys.exit(f"ERROR: selectors.json not found at {SELECTORS_PATH}")
    with open(SELECTORS_PATH, "r", encoding="utf-8") as f:
        return json.load(f)

def main():
    args = sys.argv[1:]
    if len(args) < 4:
        print("Usage: python tools/print_scraper_urls.py <location> <checkin> <checkout> <guests> [--only SCRAPER1 SCRAPER2 ...]")
        sys.exit(1)

    location, checkin, checkout, guests = args[:4]
    only_scrapers = []

    if len(args) > 4:
        if args[4] == "--only" and len(args) > 5:
            only_scrapers = [s.lower() for s in args[5:]]
        else:
            sys.exit("ERROR: Invalid --only usage. Example: --only BookingCom Airbnb")

    try:
        datetime.strptime(checkin, "%Y-%m-%d")
        datetime.strptime(checkout, "%Y-%m-%d")
    except ValueError:
        sys.exit("ERROR: Dates must be in YYYY-MM-DD format")

    selectors_data = load_selectors()

    print(f"\n📍 Location: {location}")
    print(f"🗓  Check-in: {checkin}")
    print(f"🗓  Check-out: {checkout}")
    print(f"👥 Guests: {guests}\n")

    for scraper_name, cfg in selectors_data.items():
        if only_scrapers and scraper_name.lower() not in only_scrapers:
            continue

        pattern = cfg.get("search_url_pattern")
        if not pattern:
            print(f"⚠️  {scraper_name}: No search_url_pattern found")
            continue

        try:
            url = pattern.format(
                location=urllib.parse.quote_plus(location),
                checkin=checkin,
                checkout=checkout,
                guests=guests,
                rooms=1
            )
            print(f"✅ {scraper_name}: {url}")
        except KeyError as e:
            print(f"❌ {scraper_name}: Missing placeholder {e} in pattern")
        except Exception as e:
            print(f"❌ {scraper_name}: Error formatting pattern: {e}")

if __name__ == "__main__":
    main()
