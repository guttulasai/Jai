# tests/test_verification_service_verifier.py

import pytest
try:
    from modular.verification_service import verifier
except ModuleNotFoundError:
    from verification_service import verifier

def test_verify_chat_reply_valid():
    ok, issues = verifier.verify_chat_reply({"reply": "This is fine"})
    assert ok is True
    assert issues == []

@pytest.mark.parametrize("data,expected_issues", [
    ({}, ["empty reply", "too short"]),
    ({"reply": ""}, ["empty reply", "too short"]),
    ({"reply": "hi"}, ["too short"]),
    ({"reply": "x" * 2001}, ["too long"]),
])
def test_verify_chat_reply_invalid_cases(data, expected_issues):
    ok, issues = verifier.verify_chat_reply(data)
    assert ok is False
    for issue in expected_issues:
        assert issue in issues

def test_verify_suggest_response_valid():
    data = {"items": [{"city": "X", "score": 1.0, "top_spots": []}]}
    ok, issues = verifier.verify_suggest_response(data)
    assert ok is True
    assert issues == []

def test_verify_suggest_response_invalid_type():
    ok, issues = verifier.verify_suggest_response({"items": "notalist"})
    assert ok is False
    assert "items not a list" in issues

def test_verify_suggest_response_missing_fields():
    data = {"items": [{}]}
    ok, issues = verifier.verify_suggest_response(data)
    assert ok is False
    assert "item 0 missing fields" in issues
