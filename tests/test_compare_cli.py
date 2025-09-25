# modular/tests/test_compare_cli.py

import sys, io, os
import runpy
import contextlib
import pytest

def test_compare_cli_flags_parsing(monkeypatch):
    # Use stub mode to avoid Playwright
    monkeypatch.setenv("USE_LIVE_SCRAPERS", os.getenv("USE_LIVE_SCRAPERS", "0"))

    argv = [
        "scraper_service.compare",
        "Goa", "2025-09-01", "2025-09-05", "2",
        "--headful", "--slowmo", "300"
    ]
    monkeypatch.setattr(sys, "argv", argv)

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        runpy.run_module("scraper_service.compare", run_name="__main__")

    out = buf.getvalue()
    # Sanity checks: printed results include Success and some scraper names
    assert "Success:" in out
    assert any(src in out for src in ["Agoda", "Booking", "Goibibo", "MakeMyTrip"])
    # Env propagation
    assert os.getenv("HEADLESS") == "0"
    assert os.getenv("SLOWMO") == "300"
