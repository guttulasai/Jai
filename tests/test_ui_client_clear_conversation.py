# modular/tests/test_ui_client_clear_conversation.py

import types
import ui_client.main as main

class DummyBubble:
    def __init__(self): self.text = ""

def test_clear_conversation_resets_and_streams(monkeypatch):
    ui = main.ChatUI()
    ui.ids = types.SimpleNamespace(chat_layout=types.SimpleNamespace(clear_widgets=lambda: None))
    ui.add_message = lambda *a, **k: DummyBubble()
    ui.speak = lambda *_: None
    ui.conversation_history = [{"role": "user", "content": "old"}]

    # Make Clock.schedule_once immediate
    monkeypatch.setattr(main.Clock, "schedule_once", lambda fn, *a, **k: fn(0))

    ui.clear_conversation()

    # After clear, history should be empty or contain only intro
    assert any("travel companion" in m["content"].lower() for m in ui.conversation_history)
