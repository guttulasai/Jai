# tests/test_verifier_phase3.py

try:
    from modular.verification_service import verifier
except ModuleNotFoundError:
    from verification_service import verifier

try:
    from modular.verification_service.config import settings
except ModuleNotFoundError:
    from verification_service.config import settings

def test_verify_chat_reply_respects_limits():
    ok, issues = verifier.verify_chat_reply({"reply": ""})
    assert not ok and "empty reply" in issues

    ok, issues = verifier.verify_chat_reply({"reply": "a" * (settings.MAX_REPLY_LENGTH + 1)})
    assert not ok and "too long" in issues

    ok, issues = verifier.verify_chat_reply({"reply": "ok"})
    assert (len("ok") >= settings.MIN_REPLY_LENGTH) == ok

def test_verify_suggest_response_max_top_spots():
    data = {
        "items": [
            {"city": "X", "score": 1.0, "top_spots": ["s"] * (settings.MAX_TOP_SPOTS + 1)}
        ]
    }
    ok, issues = verifier.verify_suggest_response(data)
    assert not ok
    assert any("too many top_spots" in i for i in issues)
