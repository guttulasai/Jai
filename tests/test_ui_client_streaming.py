# modular/tests/test_ui_client_streaming.py

import types
import json
import ui_client.main as main

class DummyResp:
    def __init__(self, lines):
        self._lines = lines
        self.status_code = 200
        self.text = ""
    def raise_for_status(self): pass
    def __enter__(self): return self
    def __exit__(self, *a): pass
    def iter_lines(self, decode_unicode=True):
        for line in self._lines:
            yield line

class DummyBubble:
    def __init__(self): self.text = ""

def test_send_chat_stream_updates_bubble(monkeypatch):
    ui = main.ChatUI()
    ui.ids = types.SimpleNamespace(thinking_label=types.SimpleNamespace(text=""))
    bubble = DummyBubble()

    # Make Kivy Clock immediate
    monkeypatch.setattr(main.Clock, "schedule_once", lambda fn, *a, **k: fn(0))

    # Mock streaming SSE
    lines = [
        "data: " + json.dumps({"token": "Hello, "}),
        "data: " + json.dumps({"token": "world!"}),
        "data: [DONE]",
    ]
    monkeypatch.setattr(main.requests, "post", lambda *a, **k: DummyResp(lines))

    ui._send_chat("hi", bubble)
    assert "Hello, world!" in bubble.text
    assert ui.ids.thinking_label.text == ""  # hidden after first token
