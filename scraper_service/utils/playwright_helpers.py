# scraper_service/utils/playwright_helpers.py

import os
from functools import wraps
from playwright.sync_api import sync_playwright
from modular.common.utils.perf import time_block

def with_browser(func):
    """
    Decorator to handle Playwright browser lifecycle for synchronous scrapers.
    Respects HEADLESS and SLOWMO environment variables set by compare.py.
    """
    @wraps(func)
    def wrapper(*args, **kwargs):
        headless = os.getenv("HEADLESS", "1") == "1"
        slowmo = int(os.getenv("SLOWMO", "0"))

        if not headless:
            print(f"[with_browser] Launching browser in headful mode with slowmo={slowmo}ms")

        with time_block("with_browser total"):
            with sync_playwright() as p:
                with time_block("with_browser.launch"):
                    browser = p.chromium.launch(headless=headless, slow_mo=slowmo)
                page = browser.new_page()
                try:
                    return func(page, *args, **kwargs)
                finally:
                    with time_block("with_browser.close"):
                        browser.close()
    return wrapper

def safe_texts(page, selector):
    """
    Safely extract all inner texts for a given selector.
    Returns an empty list if any exception occurs.
    """
    try:
        with time_block(f"safe_texts:{selector}"):
            return page.locator(selector).all_inner_texts()
    except Exception:
        return []

