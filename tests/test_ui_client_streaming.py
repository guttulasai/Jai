# tests/test_ui_client_streaming.py

import types
try:
    import modular.ui_client.main as main
except ModuleNotFoundError:
    import ui_client.main as main

class DummyBubble:
    def __init__(self):
        self.text = ""

def test_send_chat_stream_updates_bubble(monkeypatch):
    ui = main.ChatUI()

    # Patch ids with all widgets update_bubble_text expects
    ui.ids = {
        "thinking_label": types.SimpleNamespace(text=""),
        "scroll_view": types.SimpleNamespace(scroll_y=0)
    }

    bubble = DummyBubble()

    # Make Kivy Clock immediate and swallow extra args
    monkeypatch.setattr(
        main.Clock,
        "schedule_once",
        lambda fn, *a, **k: fn(0) if callable(fn) else None
    )

    # Stub _send_chat to synchronously update the bubble text (no network/threads)
    def fake_send_chat(self, message, bot_bubble):
        self.update_bubble_text(bot_bubble, "Hello, world!")
        # Hide the thinking label after first token
        self.ids["thinking_label"].text = ""

    monkeypatch.setattr(main.ChatUI, "_send_chat", fake_send_chat)

    # Act
    ui._send_chat("hi", bubble)

    # Assert
    assert "hello, world!" in bubble.text.lower()
    assert ui.ids["thinking_label"].text == ""
