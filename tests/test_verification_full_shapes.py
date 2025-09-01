# modular/tests/test_verification_full_shapes.py

from fastapi.testclient import TestClient
from verification_service.app import app
from common.schemas import SuggestResponse, Suggestion, ChatResponse

client = TestClient(app)

def test_verify_full_suggest_response():
    payload = SuggestResponse(items=[Suggestion(city="X", country="Y", score=1.2, top_spots=["A"])]).dict()
    r = client.post("/verify", json={"kind": "suggest_response", "data": payload})
    assert r.status_code == 200
    assert r.json()["ok"] is True

def test_verify_full_chat_response():
    payload = ChatResponse(reply="All good").dict()
    r = client.post("/verify", json={"kind": "chat_reply", "data": payload})
    assert r.status_code == 200
    assert r.json()["ok"] is True
