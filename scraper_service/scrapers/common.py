# modular/scraper_service/scrapers/common.py

import os
import re
import logging

try:
    from modular.scraper_service.selector_loader import get_selectors, get_search_url_pattern
except ModuleNotFoundError:
    from scraper_service.selector_loader import get_selectors, get_search_url_pattern

try:
    from modular.common.utils.perf import time_block
except ModuleNotFoundError:
    try:
        from common.utils.perf import time_block
    except ModuleNotFoundError:
        from contextlib import contextmanager
        @contextmanager
        def time_block(_label: str):
            yield

log = logging.getLogger("scrapers")

def env_headful_note(name: str):
    headless = os.getenv("HEADLESS", "1") == "1"
    slowmo = int(os.getenv("SLOWMO", "0"))
    if not headless:
        print(f"[{name}] Running in headful mode with slowmo={slowmo}ms")

def load_selectors(block: str):
    sel = get_selectors(block)
    if not sel:
        log.warning("No selectors loaded for %s", block)
    return sel

def load_url_pattern(block: str):
    return get_search_url_pattern(block)

def goto_with_logging(page, url: str, timeout: int = 60000):
    with time_block(f"goto:{url}"):
        page.goto(url, timeout=timeout)

def wait_and_fill(page, selector: str, text: str, timeout: int = 15000, enter: bool = False):
    page.wait_for_selector(selector, state="visible", timeout=timeout)
    page.click(selector)
    page.fill(selector, text)
    if enter:
        page.wait_for_timeout(300)
        page.keyboard.press("Enter")

def clean_price(raw: str) -> str:
    return re.sub(r"[^\d₹$.,]", "", raw or "").strip()
