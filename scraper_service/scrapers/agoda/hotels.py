# modular/scraper_service/scrapers/agoda/hotels.py

import urllib.parse
from typing import List, Dict
from datetime import datetime

from ..base import BaseScraper

try:
    from modular.common.schemas import HotelOption, CompareRequest
except ModuleNotFoundError:
    from common.schemas import HotelOption, CompareRequest

try:
    from modular.scraper_service.utils.playwright_helpers import with_browser, safe_texts
except ModuleNotFoundError:
    from scraper_service.utils.playwright_helpers import with_browser, safe_texts

from ..common import (
    env_headful_note,
    load_selectors,
    clean_price,
    goto_with_logging,
)

try:
    from modular.common.utils.perf import time_block
except ModuleNotFoundError:
    from common.utils.perf import time_block


class AgodaHotelsScraper(BaseScraper):
    source = "AgodaHotels"

    @with_browser
    def suggest(self, page, query: str) -> List[Dict]:
        with time_block(f"{self.source}:suggest total"):
            sel = load_selectors(self.source)
            env_headful_note("AgodaHotelsScraper")

            goto_with_logging(page, "https://www.agoda.com")

            try:
                page.wait_for_selector(sel["search_box"], state="visible", timeout=15000)
            except Exception:
                print(f"[AgodaHotelsScraper] Search box not found: {sel.get('search_box')}")
                return []

            page.click(sel["search_box"])
            page.fill(sel["search_box"], query)

            # Dump DOM snapshot after typing, for verification
            try:
                html = page.content()
                with open("/tmp/agoda_hotels_suggest.html", "w", encoding="utf-8") as f:
                    f.write(html)
                print("[DEBUG] Saved DOM snapshot for hotels suggestion step")
            except Exception as e:
                print(f"[DEBUG] Could not dump DOM: {e}")

            try:
                page.wait_for_selector(sel.get("suggestion_item") or "[data-selenium='autosuggest-item']", timeout=10000)
            except Exception:
                print(f"[AgodaHotelsScraper] Suggestion dropdown not found for query={query}")
                return []

            suggestions = []
            for el in page.query_selector_all(sel.get("suggestion_item") or "[data-selenium='autosuggest-item']"):
                city_text = el.query_selector(sel.get("city", "")).inner_text().strip() if sel.get("city") else ""
                country_text = el.query_selector(sel.get("country", "")).inner_text().strip() if sel.get("country") else ""
                if city_text:
                    suggestions.append({
                        "city": city_text,
                        "country": country_text,
                        "score": 1.0,
                        "top_spots": []
                    })
            return suggestions

    @with_browser
    def compare_prices(self, page, request: CompareRequest) -> List[HotelOption]:
        with time_block(f"{self.source}:compare_prices total"):
            sel = load_selectors(self.source)
            env_headful_note("AgodaHotelsScraper")

            def dismiss_cookie_banner():
                try:
                    hide_button = page.locator("button.zepto-info-bar-settings-button:has-text('Hide')")
                    if hide_button.is_visible(timeout=5000):
                        print("[DEBUG] Found cookie banner 'Hide' button. Clicking...")
                        hide_button.click()
                        hide_button.wait_for(state="hidden", timeout=5000)
                except Exception as e:
                    print(f"[DEBUG] No cookie banner or an error occurred: {e}")

            goto_with_logging(page, "https://www.agoda.com/")
            dismiss_cookie_banner()
            
            dest_input_selector = "[data-selenium='textInput']"
            suggestion_item_selector = sel.get("suggestion_item") or "[data-selenium='autosuggest-item']"
            
            page.wait_for_selector(dest_input_selector, state="visible", timeout=10000)
            page.click(dest_input_selector)
            page.fill(dest_input_selector, request.location)

            # Dump DOM snapshot after typing, for verification
            try:
                html = page.content()
                with open("/tmp/agoda_hotels_compare.html", "w", encoding="utf-8") as f:
                    f.write(html)
                print("[DEBUG] Saved DOM snapshot for hotels compare step")
            except Exception as e:
                print(f"[DEBUG] Could not dump DOM: {e}")

            page.wait_for_selector(suggestion_item_selector, state="visible", timeout=5000)

            suggestions = page.query_selector_all(suggestion_item_selector)
            clicked = False
            for s in suggestions:
                text = s.inner_text().strip()
                if request.location.lower() in text.lower() and "city" in text.lower():
                    s.click()
                    clicked = True
                    break
            if not clicked and suggestions:
                suggestions[0].click()

            page.wait_for_function(
                f"""([selector, location]) => {{
                    const el = document.querySelector(selector);
                    return el && el.value && el.value.toLowerCase().includes(location.toLowerCase());
                }}""",
                arg=[dest_input_selector, request.location],
                timeout=5000
            )

            checkin_set = self.ensure_date(page, sel, "[data-selenium='checkInBox']", request.checkin)
            checkout_set = self.ensure_date(page, sel, "[data-selenium='checkOutBox']", request.checkout)

            if not checkin_set or not checkout_set:
                print("[ERROR] Could not set one or both dates. Aborting search.")
                return []
            
            print("[DEBUG] Clicking search button...")
            search_btn = "button[type='submit'], button:has-text('SEARCH')"
            page.wait_for_selector(search_btn, state="visible", timeout=5000)
            with page.expect_navigation():
                page.click(search_btn)

            print("[DEBUG] Waiting for results to load...")
            page.wait_for_selector("div.SearchResult", timeout=30000)
            page.wait_for_selector(sel["price"], timeout=30000)

            print("[DEBUG] Results page loaded. Scrolling to load more...")
            for _ in range(3):
                page.mouse.wheel(0, 2000)
                page.wait_for_timeout(1000)

            names = safe_texts(page, sel["hotel_name"])
            prices = safe_texts(page, sel["price"])
            ratings = safe_texts(page, sel.get("rating") or "")
            links = [page.url for _ in range(len(names))]

            hotels: List[HotelOption] = []
            for i, name in enumerate(names):
                raw_price = prices[i] if i < len(prices) else ""
                rating = ratings[i] if i < len(ratings) else None
                link = links[i] if i < len(links) else None
                price_val = float(clean_price(raw_price).replace(",", "") or 0)
                hotels.append(
                    HotelOption(
                        service="Agoda",
                        price=price_val,
                        currency="INR",
                        url=link,
                        rating=rating.strip() if rating else None,
                        name=name.strip()
                    )
                )
            
            print(f"[DEBUG] Found {len(hotels)} hotels.")
            return hotels

    def ensure_date(self, page, sel, selector_box: str, target_date) -> bool:
        """Selects a date in a two-month view calendar for hotels, with debug output."""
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

        aria_label = target_dt.strftime("%-d %b %Y")  # e.g. "30 Oct 2025"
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

            print(f"[DEBUG] Captions found (hotels): {captions}")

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
    # Example hard-coded request for quick testing
    req = CompareRequest(
        location="New Delhi",
        checkin="2025-10-27",
        checkout="2025-10-30",
        guests=2,
        rooms=1
    )
    scraper = AgodaHotelsScraper()
    results = scraper.compare_prices(req)
    for hotel in results:
        print(hotel)