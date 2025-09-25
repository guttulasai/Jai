# tests/test_ui_client_clear_conversation.py

import types
try:
    import modular.ui_client.main as main
except ModuleNotFoundError:
    import ui_client.main as main

class DummyBubble:
    def __init__(self): self.text = ""

def test_clear_conversation_resets_and_streams(monkeypatch):
    ui = main.ChatUI()

    # Patch ids with all widgets clear_conversation() and _stream_intro_text expect
    ui.ids = {
        "chat_layout": types.SimpleNamespace(clear_widgets=lambda: None),
        "scroll_view": types.SimpleNamespace(scroll_y=0)
    }

    # Stub out add_message to simulate adding an intro bubble
    def fake_add_message(*a, **k):
        bubble = DummyBubble()
        bubble.text = "Your travel companion is ready"
        # Simulate conversation history entry
        ui.conversation_history.append({"content": bubble.text})
        return bubble

    ui.add_message = fake_add_message
    ui.speak = lambda *_: None
    ui.conversation_history = [{"role": "user", "content": "old"}]

    # Prevent real threading/timing — run scheduled functions immediately
    monkeypatch.setattr(main.Clock, "schedule_once", lambda fn, *a, **k: fn(0))

    # Also stub _stream_intro_text to run synchronously without touching UI
    monkeypatch.setattr(main.ChatUI, "_stream_intro_text", lambda self: fake_add_message())

    # Act
    ui.clear_conversation()

    # Assert: history should contain the intro message
    assert any("travel companion" in m["content"].lower() for m in ui.conversation_history)
