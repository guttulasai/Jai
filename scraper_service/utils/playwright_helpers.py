# scraper_service/utils/playwright_helpers.py

import os
from functools import wraps

# ✅ Ensure sync_playwright is importable at module level for tests
try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None

# Dual import so it works whether tests run from repo root or modular/
try:
    from modular.common.utils.perf import time_block
except ModuleNotFoundError:
    try:
        from common.utils.perf import time_block
    except ModuleNotFoundError:
        # Safe no-op fallback if perf helper isn't available
        from contextlib import contextmanager

        @contextmanager
        def time_block(_label: str):
            yield


def _is_live_mode() -> bool:
    """
    Decide whether to launch a real browser.
    - USE_LIVE_SCRAPERS=1 enables live mode.
    - TEST_MODE=1 forces stub mode (default).
    """
    use_live = os.getenv("USE_LIVE_SCRAPERS", "0") == "1"
    test_mode = os.getenv("TEST_MODE", "1") == "1"
    return use_live and not test_mode


class DummyLocator:
    def all_inner_texts(self):
        # Return predictable dummy values so tests can assert truthiness
        return ["Dummy1", "Dummy2", "Dummy3"]

    def __getattr__(self, _name):
        # Any other locator method becomes a no-op
        return lambda *a, **k: None


class DummyPage:
    """
    Stub page for scraper stub mode:
    - page.goto(), locator(), etc. become no-ops
    - page.url is a harmless string so HotelOption(link=…) passes validation
    """
    def __init__(self):
        self.url = "http://stubbed.agoda"

    def goto(self, *a, **k):
        return None

    def locator(self, *a, **k):
        return DummyLocator()

    def __getattr__(self, _name):
        return lambda *a, **k: None


def with_browser(func):
    """
    Decorator to handle Playwright browser lifecycle for synchronous scrapers.
    """
    @wraps(func)
    def wrapper(*args, **kwargs):
        if args:
            instance, *rest = args
        else:
            instance, rest = None, []

        if not _is_live_mode():
            dummy = DummyPage()
            return func(instance, dummy, *rest, **kwargs)

        if sync_playwright is None:
            raise RuntimeError("Playwright is not installed or not importable")

        headless = os.getenv("HEADLESS", "1") == "1"
        slowmo = int(os.getenv("SLOWMO", "0"))

        with time_block("with_browser total"):
            with sync_playwright() as p:
                with time_block("with_browser.launch"):
                    browser = p.chromium.launch(headless=headless, slow_mo=slowmo)
                page = browser.new_page()
                try:
                    return func(instance, page, *rest, **kwargs)
                finally:
                    with time_block("with_browser.close"):
                        browser.close()
    return wrapper


def safe_texts(page, selector):
    """
    Safely extract all inner texts for a given selector.
    """
    if not _is_live_mode():
        return ["Dummy1", "Dummy2", "Dummy3"]

    # Live mode: if page is missing, bail out
    if page is None:
        return []

    try:
        with time_block(f"safe_texts:{selector}"):
            return page.locator(selector).all_inner_texts()
    except Exception:
        return []
