# tests/test_verification_full_shapes.py

from fastapi.testclient import TestClient
try:
    from modular.verification_service.app import app
except ModuleNotFoundError:
    from verification_service.app import app

try:
    from modular.verification_service.config import settings
except ModuleNotFoundError:
    from verification_service.config import settings

try:
    from modular.common.schemas import SuggestResponse, Suggestion, ChatResponse
except ModuleNotFoundError:
    from common.schemas import SuggestResponse, Suggestion, ChatResponse

client = TestClient(app)
API_HEADERS = {"x-api-key": settings.INTERNAL_API_KEY}

def test_verify_full_suggest_response():
    payload = SuggestResponse(
        items=[Suggestion(city="X", country="Y", score=1.2, top_spots=["A"])]
    ).dict()
    r = client.post(
        "/verify",
        json={"kind": "suggest_response", "data": payload},
        headers=API_HEADERS
    )
    assert r.status_code == 200
    assert r.json()["ok"] is True

def test_verify_full_chat_response(client, api_headers):
    payload = ChatResponse(reply="All good").dict()
    r = client.post(
        "/verify",
        json={"kind": "chat_reply", "data": payload},
        headers=api_headers
    )
    assert r.status_code == 200
    assert r.json()["ok"] is True
