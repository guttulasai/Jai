# tests/test_ui_client_main.py

import re
import types
import pytest
from datetime import datetime
try:
    import modular.ui_client.main as main
except ModuleNotFoundError:
    import ui_client.main as main


# pytest.skip("Skipping UI tests until ui.kv loading is fixed in CI", allow_module_level=True)

class DummyBubble:
    def __init__(self):
        self.text = ""

def test_get_dynamic_intro_morning(monkeypatch):
    monkeypatch.setattr(main, "datetime", datetime)
    # Force hour
    class DummyDT:
        @staticmethod
        def now():
            return datetime(2025, 1, 1, 9, 0, 0)
    monkeypatch.setattr(main, "datetime", DummyDT)
    ui = main.ChatUI()
    intro = ui.get_dynamic_intro()
    assert "Good morning" in intro

def test_handle_price_comparison_request_parsing(monkeypatch):
    ui = main.ChatUI()
    ui.ids = {"thinking_label": types.SimpleNamespace(text="")}
    ui.add_message = lambda *a, **k: DummyBubble()
    ui.hide_thinking = lambda *_: None
    ui.update_bubble_text = lambda *a, **k: None
    ui.speak = lambda *_: None

    called = {}
    def fake_post(url, json, timeout):
        called["payload"] = json
        class R:
            def raise_for_status(self): pass
            def json(self): return {"success": True, "results": [{"name": "H", "price": "₹1", "source": "X"}]}
        return R()
    monkeypatch.setattr(main.requests, "post", fake_post)

    ui.handle_price_comparison_request("compare prices for Goa from 2025-09-01 to 2025-09-05 for 2 guests")
    assert called["payload"]["location"] == "Goa"
    assert called["payload"]["guests"] == 2

def test_handle_price_comparison_request_invalid(monkeypatch):
    ui = main.ChatUI()
    ui.ids = {"thinking_label": types.SimpleNamespace(text="")}
    ui.add_message = lambda *a, **k: DummyBubble()
    ui.hide_thinking = lambda *_: None
    ui.update_bubble_text = lambda *a, **k: None
    ui.speak = lambda *_: None

    ui.handle_price_comparison_request("compare something wrong")
    # Should not raise
