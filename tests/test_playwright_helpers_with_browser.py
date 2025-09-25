# tests/test_playwright_helpers_with_browser.py

import os
import types
import pytest
try:
    from modular.scraper_service.utils.playwright_helpers import with_browser
except ModuleNotFoundError:
    from scraper_service.utils.playwright_helpers import with_browser

class FakePage:
    pass

class FakeBrowser:
    def new_page(self): return FakePage()
    def close(self): pass

class FakeChromium:
    def __init__(self, seen): self.seen = seen
    def launch(self, headless=True, slow_mo=0):
        self.seen["headless"] = headless
        self.seen["slow_mo"] = slow_mo
        return FakeBrowser()

class FakePlaywright:
    def __init__(self, seen): self.chromium = FakeChromium(seen)

class FakeContext:
    def __init__(self, seen): self.seen = seen
    def __enter__(self): return FakePlaywright(self.seen)
    def __exit__(self, *args): pass

def test_with_browser_passes_env_config(monkeypatch):
    seen = {}
    monkeypatch.setenv("HEADLESS", "0")
    monkeypatch.setenv("SLOWMO", "250")

    monkeypatch.setattr("scraper_service.utils.playwright_helpers.sync_playwright", lambda: FakeContext(seen))

    called = {}
    @with_browser
    def fn(page, x):
        called["page_type"] = type(page).__name__
        return x * 2

    assert fn(21) == 42
    assert called["page_type"] == "FakePage"
    assert seen["headless"] is False
    assert seen["slow_mo"] == 250
