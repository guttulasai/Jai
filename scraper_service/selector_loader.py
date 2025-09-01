# scraper_service/selector_loader.py

import json
import os
import sys

# Path to selectors.json
_SELECTORS_PATH = os.path.join(os.path.dirname(__file__), "selectors.json")

# Default selectors for fallback
_FALLBACK_SELECTORS = {
    "agoda": {
        "search_url_pattern": "https://www.agoda.com/search?city={location}&checkIn={checkin}&checkOut={checkout}&rooms={rooms}&adults={guests}",
        "hotel_name": ".PropertyCard__HotelName",
        "price": ".PropertyCard__Price",
        "rating": ".ReviewScore__score"
    },
    "booking": {
        "search_url_pattern": "https://www.booking.com/searchresults.html?ss={location}&checkin_year_month_monthday={checkin}&checkout_year_month_monthday={checkout}&group_adults={guests}&no_rooms={rooms}",
        "hotel_name": "div[data-testid='title']",
        "price": "span[data-testid='price-and-discounted-price']",
        "rating": "div[data-testid='review-score']"
    },
    "goibibo": {
        "search_url_pattern": "https://www.goibibo.com/hotels/hotels-in-{location}/?checkin={checkin}&checkout={checkout}&cc=IN&adults={guests}&rooms={rooms}",
        "hotel_name": ".HotelCardstyles__HotelName",
        "price": ".HotelCardstyles__CurrentPrice",
        "rating": ".HotelCardstyles__Rating"
    },
    "makemytrip": {
        "search_url_pattern": "https://www.makemytrip.com/hotels/hotel-listing/?checkin={checkin}&checkout={checkout}&locusId={location}&roomStayQualifier=1e{guests}e0&city={location}",
        "hotel_name": ".listingRowOuter .makeFlex .latoBlack",
        "price": ".priceDetails .actualPrice",
        "rating": ".ratingValue"
    }
}

# Try loading selectors.json
_SELECTORS = {}
if os.path.exists(_SELECTORS_PATH):
    try:
        with open(_SELECTORS_PATH, "r", encoding="utf-8") as f:
            _SELECTORS = json.load(f)
    except Exception as e:
        print(f"[selector_loader] ERROR reading selectors.json: {e}", file=sys.stderr)
else:
    print(f"[selector_loader] WARNING: selectors.json not found at {_SELECTORS_PATH}", file=sys.stderr)


def get_selectors(scraper_name: str) -> dict:
    """
    Return the CSS selectors dict for the given scraper name.
    Falls back to defaults if not found.
    """
    if scraper_name in _SELECTORS:
        return _SELECTORS[scraper_name]
    elif scraper_name in _FALLBACK_SELECTORS:
        print(f"[selector_loader] WARNING: Using fallback selectors for '{scraper_name}'", file=sys.stderr)
        return _FALLBACK_SELECTORS[scraper_name]
    else:
        raise KeyError(f"No selectors found for scraper '{scraper_name}'")


def get_search_url_pattern(scraper_name: str) -> str:
    """
    Return the search URL pattern for the given scraper name.
    Falls back to defaults if not found.
    """
    selectors = get_selectors(scraper_name)
    if "search_url_pattern" in selectors:
        return selectors["search_url_pattern"]
    elif scraper_name in _FALLBACK_SELECTORS:
        print(f"[selector_loader] WARNING: Using fallback URL pattern for '{scraper_name}'", file=sys.stderr)
        return _FALLBACK_SELECTORS[scraper_name]["search_url_pattern"]
    else:
        raise KeyError(f"No search_url_pattern found for scraper '{scraper_name}'")
