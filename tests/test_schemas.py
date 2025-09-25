# tests/test_schemas.py

try:
    from modular.common.schemas import CompareRequest, CompareResponse, HotelOption, HealthResponse, ChatRequest, ChatResponse, Suggestion, SuggestResponse
except ModuleNotFoundError:
    from common.schemas import CompareRequest, CompareResponse, HotelOption, HealthResponse, ChatRequest, ChatResponse, Suggestion, SuggestResponse

try:
    from modular.common import schemas
except ModuleNotFoundError:
    from common import schemas
import pytest

def test_compare_request_valid():
    req = CompareRequest(
        location="Goa",
        checkin="2025-09-01",
        checkout="2025-09-05",
        guests=2
    )
    assert req.location == "Goa"
    assert req.guests == 2

def test_compare_request_invalid_guests():
    with pytest.raises(ValueError):
        CompareRequest(location="Goa", checkin="2025-09-01", checkout="2025-09-05", guests=0)

def test_compare_response_structure():
    hotel = HotelOption(name="Sunrise Inn", price="₹3200", source="Agoda")
    res = CompareResponse(success=True, results=[hotel])
    assert res.success is True
    assert res.results[0].name == "Sunrise Inn"

def test_health_response_defaults():
    h = schemas.HealthResponse()
    assert h.status == "ok"

def test_chat_request_and_response_roundtrip():
    req = schemas.ChatRequest(message="Hello there")
    assert req.message == "Hello there"
    resp = schemas.ChatResponse(reply="Hi back")
    assert resp.reply == "Hi back"

def test_suggestion_and_suggest_response():
    sugg = schemas.Suggestion(city="Paris", country="France", score=1.5, top_spots=["Eiffel Tower"])
    resp = schemas.SuggestResponse(items=[sugg])
    assert resp.items[0].city == "Paris"
    assert resp.items[0].top_spots == ["Eiffel Tower"]

def test_verification_request_and_response_defaults():
    vreq = schemas.VerificationRequest(kind="chat_reply", data={"reply": "ok"})
    assert vreq.kind == "chat_reply"
    vresp = schemas.VerificationResponse(ok=True)
    assert vresp.ok is True
    assert vresp.issues == []

def test_compare_request_and_response_with_hotel_option():
    hotel = schemas.HotelOption(name="Test Hotel", price="$100", source="TestSource", rating="4.5", link="http://example.com")
    req = schemas.CompareRequest(location="Goa", checkin="2025-09-01", checkout="2025-09-05", guests=2)
    assert req.location == "Goa"
    resp = schemas.CompareResponse(success=True, results=[hotel])
    assert resp.results[0].name == "Test Hotel"
    assert resp.results[0].rating == "4.5"