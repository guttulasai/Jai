# modular/scraper_service/scrapers/agoda/flights.py

import urllib.parse
from typing import List
from datetime import datetime

from ..base import BaseScraper
from ..common import env_headful_note, load_selectors, clean_price, goto_with_logging

try:
    from modular.common.schemas import FlightOption, FlightCompareRequest
except ModuleNotFoundError:
    from common.schemas import FlightOption, FlightCompareRequest

try:
    from modular.scraper_service.utils.playwright_helpers import with_browser, safe_texts
except ModuleNotFoundError:
    from scraper_service.utils.playwright_helpers import with_browser, safe_texts

try:
    from modular.common.utils.perf import time_block
except ModuleNotFoundError:
    from common.utils.perf import time_block


class AgodaFlightsScraper(BaseScraper):
    source = "AgodaFlights"

    @with_browser
    def compare_flights(self, page, request: FlightCompareRequest) -> List[FlightOption]:
        with time_block(f"{self.source}:compare_flights total"):
            sel = load_selectors(self.source)
            env_headful_note("AgodaFlightsScraper")

            # Go to flights page
            goto_with_logging(page, "https://www.agoda.com/flights")

            # Fill origin and destination
            page.fill(sel["origin_input"], request.origin)
            page.fill(sel["destination_input"], request.destination)

            # Dump DOM snapshot after typing, for verification
            try:
                html = page.content()
                with open("/tmp/agoda_flights_suggest.html", "w", encoding="utf-8") as f:
                    f.write(html)
                print("[DEBUG] Saved DOM snapshot for flights suggestion step")
            except Exception as e:
                print(f"[DEBUG] Could not dump DOM: {e}")

            # Determine suggestion selector with fallback
            suggestion_selector = sel.get("suggestion_item") or "[data-selenium='suggestion-text']"
            try:
                page.wait_for_selector(suggestion_selector, timeout=10000)
                page.click(suggestion_selector)
            except Exception as e:
                print(f"[WARNING] Could not select suggestion: {e}")

            # Select departure date
            if not self.ensure_date(page, sel, sel["date_selector"], request.date):
                print("[ERROR] Could not set departure date. Aborting search.")
                return []

            # Click the search button
            page.click(sel["search_button"])

            # Wait for flights to load
            page.wait_for_selector(sel["flight_card"], timeout=30000)

            # Extract flights
            airlines = safe_texts(page, sel["airline_name"])
            prices = safe_texts(page, sel["price"])

            flights: List[FlightOption] = []
            for i, airline in enumerate(airlines):
                raw_price = prices[i] if i < len(prices) else "N/A"
                flights.append(
                    FlightOption(
                        airline=airline.strip(),
                        price=float(clean_price(raw_price).replace(",", "") or 0),
                        source=self.source,
                        link=page.url
                    )
                )

            print(f"[DEBUG] Found {len(flights)} flights.")
            return flights

    def ensure_date(self, page, sel, selector_box: str, target_date) -> bool:
        """Selects a date in a two-month view calendar for flights, with debug output."""
        if isinstance(target_date, str):
            target_date_str = target_date
            target_dt = datetime.strptime(target_date, "%Y-%m-%d")
        elif hasattr(target_date, "strftime"):
            target_date_str = target_date.strftime("%Y-%m-%d")
            target_dt = target_date
        else:
            raise ValueError(f"Unsupported date type: {type(target_date)}")

        page.wait_for_selector(selector_box, state="visible", timeout=10000)
        page.click(selector_box)

        # ✅ More flexible locator: match by data-date OR aria-label
        aria_label = target_dt.strftime("%-d %b %Y")  # e.g. "13 Oct 2025"
        date_cell_locator = page.locator(
            f"[data-date='{target_date_str}'], [aria-label*='{aria_label}']"
        )

        next_btn_selector = sel.get("next_month_button") or "[data-selenium='calendar-next-month-button']"
        next_btn_locator = page.locator(next_btn_selector)

        max_clicks = 12
        clicks = 0

        while not date_cell_locator.is_visible(timeout=1000):
            caption_selector = sel.get("month_caption") or ".DayPicker-Caption"
            captions = [c.inner_text().strip() for c in page.locator(caption_selector).all()]
            if not captions:
                captions = [c.inner_text().strip() for c in page.locator("[class*='Caption']").all()]

            print(f"[DEBUG] Captions found (flights): {captions}")

            try:
                if any(
                    cap.split()[0].lower() == target_dt.strftime("%B").lower()
                    and int(cap.split()[1]) == target_dt.year
                    for cap in captions
                ):
                    break
            except Exception as e:
                print(f"[WARNING] Unexpected calendar header format: {captions} ({e})")

            if clicks >= max_clicks:
                print(f"[WARNING] Reached max month navigations ({max_clicks}) without finding {target_date_str}")
                return False

            if next_btn_locator.is_visible(timeout=500) and next_btn_locator.is_enabled():
                print("[DEBUG] Navigating to next month...")
                next_btn_locator.click()
                clicks += 1
                page.wait_for_timeout(300)
            else:
                print(f"[WARNING] Could not find or click next month button for date {target_date_str}.")
                return False

        if date_cell_locator.is_visible(timeout=2000):
            date_cell_locator.click()
            print(f"[DEBUG] Clicked target date: {target_date_str}")
            return True

        print(f"[WARNING] Could not set date {target_date_str}.")
        return False


# 🔹 Optional: direct smoke test entrypoint
if __name__ == "__main__":
    from modular.common.schemas import FlightCompareRequest

    # Example hard-coded request for quick testing
    req = FlightCompareRequest(
        origin="LHR",
        destination="JFK",
        date="2025-10-13",
        passengers=1
    )
    scraper = AgodaFlightsScraper()
    results = scraper.compare_flights(req)
    for flight in results:
        print(flight)
