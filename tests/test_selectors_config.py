# modular/tests/test_selectors_config.py

#!/usr/bin/env python3
"""
Quick helper to print formatted scraper search URLs
based on selectors.json patterns.

Usage:
    python tools/print_scraper_urls.py <location> <checkin> <checkout> <guests>
           [--only SCRAPER1 SCRAPER2 ...] [--diff]
"""

import os
import sys
import json
import urllib.parse
from datetime import datetime
from collections import defaultdict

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

def format_url(pattern, location, checkin, checkout, guests):
    return pattern.format(
        location=urllib.parse.quote_plus(location),
        checkin=checkin,
        checkout=checkout,
        guests=guests,
        rooms=1
    )

def diff_urls(urls):
    """
    Given dict {scraper: url}, compare query params and path segments.
    """
    parsed = {
        s: urllib.parse.urlparse(u)
        for s, u in urls.items()
    }

    # --- Query param diff ---
    query_map = {s: urllib.parse.parse_qs(p.query) for s, p in parsed.items()}
    all_q_keys = sorted({k for params in query_map.values() for k in params.keys()})

    print("\n🔍 Query parameter differences:\n")
    for key in all_q_keys:
        values = defaultdict(set)
        for scraper, params in query_map.items():
            values[tuple(params.get(key, []))].add(scraper)
        if len(values) > 1:
            print(f"⚠️  {key}:")
            for val, scrapers in values.items():
                print(f"   {', '.join(scrapers)} → {list(val) if val else '∅'}")

    # --- Path segment diff ---
    print("\n🛤  Path segment differences:\n")
    path_map = {s: [seg for seg in p.path.split('/') if seg] for s, p in parsed.items()}
    max_len = max(len(segments) for segments in path_map.values())
    for idx in range(max_len):
        values = defaultdict(set)
        for scraper, segments in path_map.items():
            seg_val = segments[idx] if idx < len(segments) else ''
            values[seg_val].add(scraper)
        if len(values) > 1:
            print(f"⚠️  Segment {idx}:")
            for seg_val, scrapers in values.items():
                print(f"   {', '.join(scrapers)} → '{seg_val}'")
    print()

def main():
    args = sys.argv[1:]
    if len(args) < 4:
        print("Usage: python tools/print_scraper_urls.py <location> <checkin> <checkout> <guests> [--only SCRAPER1 SCRAPER2 ...] [--diff]")
        sys.exit(1)

    location, checkin, checkout, guests = args[:4]
    only_scrapers = []
    diff_mode = False

    i = 4
    while i < len(args):
        if args[i] == "--only":
            only_scrapers = [s.lower() for s in args[i+1:] if not s.startswith("--")]
            i += len(only_scrapers) + 1
        elif args[i] == "--diff":
            diff_mode = True
            i += 1
        else:
            i += 1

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

    urls = {}
    for scraper_name, cfg in selectors_data.items():
        if only_scrapers and scraper_name.lower() not in only_scrapers:
            continue

        pattern = cfg.get("search_url_pattern")
        if not pattern:
            print(f"⚠️  {scraper_name}: No search_url_pattern found")
            continue

        try:
            url = format_url(pattern, location, checkin, checkout, guests)
            urls[scraper_name] = url
            print(f"✅ {scraper_name}: {url}")
        except KeyError as e:
            print(f"❌ {scraper_name}: Missing placeholder {e} in pattern")
        except Exception as e:
            print(f"❌ {scraper_name}: Error formatting pattern: {e}")

    if diff_mode and len(urls) > 1:
        diff_urls(urls)

if __name__ == "__main__":
    main()
