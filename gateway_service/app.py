# /gateway_service/app.py

import asyncio
from datetime import datetime
from typing import Optional, AsyncIterator, Any, Dict
import json

import httpx
from fastapi import FastAPI, HTTPException, Query, Depends
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware

try:
    from modular.common.schemas import (
        HealthResponse,
        ChatRequest,
        ChatResponse,
        SuggestResponse,
        CompareRequest,
        CompareResponse,
        FlightCompareRequest,
        FlightCompareResponse,
        ItineraryRequest,
        ItineraryResponse,
        VerificationRequest,
        VerificationResponse,
    )
except ModuleNotFoundError:
    from common.schemas import (
        HealthResponse,
        ChatRequest,
        ChatResponse,
        SuggestResponse,
        CompareRequest,
        CompareResponse,
        FlightCompareRequest,
        FlightCompareResponse,
        ItineraryRequest,
        ItineraryResponse,
        VerificationRequest,
        VerificationResponse,
    )

try:
    from modular.common.logging import time_block, get_perf_logger
except ModuleNotFoundError:
    from common.logging import time_block, get_perf_logger

try:
    from modular.llm_service.dependencies import require_api_key
except ModuleNotFoundError:
    from llm_service.dependencies import require_api_key

from .config import settings

app = FastAPI(title="Gateway Service", version="1.0.0")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=getattr(settings, "CORS_ORIGINS", ["*"]),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Downstream URLs
LLM_URL = getattr(settings, "LLM_URL", "http://localhost:8002")
SCRAPER_URL = getattr(settings, "SCRAPER_URL", "http://localhost:8001")
VERIFIER_URL = getattr(
    settings,
    "VERIFIER_URL",
    getattr(settings, "VERIFICATION_SERVICE_URL", "http://localhost:8003"),
)


# -------------------------------------------------------------------
# Internal helpers
# -------------------------------------------------------------------

def _internal_headers() -> dict:
    """Headers for internal service-to-service calls."""
    return {"x-api-key": settings.INTERNAL_API_KEY} if settings.INTERNAL_API_KEY else {}


async def _request_json(method: str, url: str, **kwargs) -> dict:
    """Generic async HTTP request returning JSON."""
    async with httpx.AsyncClient() as client:
        r = await client.request(method, url, headers=_internal_headers(), **kwargs)
        r.raise_for_status()
        return r.json()


async def _post_json(url: str, payload: dict, **kwargs) -> dict:
    return await _request_json("POST", url, json=payload, **kwargs)


async def _get_json(url: str, **kwargs) -> dict:
    return await _request_json("GET", url, **kwargs)


def _stub_if_test_mode(route_name: str, stub_data: Any):
    """Return stub_data immediately if TEST_MODE is enabled."""
    if settings.TEST_MODE:
        get_perf_logger().info(f"[STUB] {route_name} returning canned response")
        return stub_data
    return None


# -------------------------------------------------------------------
# Startup log
# -------------------------------------------------------------------

@app.on_event("startup")
async def on_startup():
    mode = "TEST_MODE" if settings.TEST_MODE else "PROD_MODE"
    get_perf_logger().info(
        f"gateway_service starting on {settings.HOST}:{settings.PORT} [{mode}]"
    )
    get_perf_logger().info(
        f"Upstreams → LLM: {LLM_URL}, SCRAPER: {SCRAPER_URL}, VERIFIER: {VERIFIER_URL}"
    )


# -------------------------------------------------------------------
# Routes
# -------------------------------------------------------------------

@app.get("/health", response_model=HealthResponse)
async def health():
    return HealthResponse()


# ----- Chat (non-streaming) -----
@app.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    if stub := _stub_if_test_mode("chat", ChatResponse(reply="hello back")):
        return stub

    try:
        with time_block("chat.total"):
            llm_data = await _post_json(f"{LLM_URL}/chat", req.model_dump(), timeout=20.0)
            reply = llm_data.get("reply", "").strip()

            ver_data = await _post_json(
                f"{VERIFIER_URL}/verify",
                VerificationRequest(kind="chat_reply", data={"reply": reply}).model_dump(),
                timeout=20.0,
            )
            ver = VerificationResponse(**ver_data)
            if not ver.ok:
                issues = "; ".join(ver.issues or ["unspecified"])
                reply = f"[Adjusted for quality: {issues}] {reply}"

        return ChatResponse(reply=reply)

    except httpx.HTTPStatusError as e:
        raise HTTPException(status_code=e.response.status_code, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Gateway chat error: {e}")


# ----- Chat (streaming) -----
@app.post("/chat/stream")
async def chat_stream(req: ChatRequest):
    if settings.TEST_MODE:
        async def fake_gen():
            yield b"data: [DONE]\n\n"
        return StreamingResponse(fake_gen(), media_type="text/event-stream")

    llm_url = f"{LLM_URL}/chat/stream"

    async def gen() -> AsyncIterator[bytes]:
        with time_block("chat_stream.total"):
            async with httpx.AsyncClient(timeout=None) as client:
                async with client.stream(
                    "POST", llm_url, json=req.model_dump(), headers=_internal_headers()
                ) as r:
                    r.raise_for_status()
                    first = True
                    async for chunk in r.aiter_bytes():
                        if first:
                            get_perf_logger().info("chat_stream.TTFC reached")
                            first = False
                        yield chunk

    return StreamingResponse(gen(), media_type="text/event-stream")


# ----- Travel suggest -----
@app.get("/travel/suggest", response_model=SuggestResponse)
async def suggest(query: str = Query(..., min_length=1)):
    if stub := _stub_if_test_mode("suggest", SuggestResponse(items=[])):
        return stub

    try:
        with time_block("suggest.total"):
            sugg_data = await _get_json(f"{SCRAPER_URL}/suggest", timeout=20.0, params={"query": query})
            try:
                ver_data = await _post_json(
                    f"{VERIFIER_URL}/verify",
                    VerificationRequest(kind="suggest_response", data=sugg_data).model_dump(),
                    timeout=20.0,
                )
                if not ver_data.get("ok", False):
                    get_perf_logger().warning(f"Suggest verification issues: {ver_data.get('issues')}")
            except Exception:
                pass
        return SuggestResponse(**sugg_data)

    except httpx.HTTPStatusError as e:
        raise HTTPException(status_code=e.response.status_code, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Gateway suggest error: {e}")


# ----- Compare prices -----
@app.post(
    "/compare_prices",
    response_model=CompareResponse,
    dependencies=[Depends(require_api_key)],
)
async def compare_prices(req: CompareRequest):
    if stub := _stub_if_test_mode(
        "compare_prices",
        CompareResponse(schema_version="1.1.0", success=True, results=[], failures=[], error=None),
    ):
        return stub

    try:
        return await _post_json(f"{SCRAPER_URL}/compare_prices", req.model_dump(), timeout=120)
    except httpx.HTTPStatusError as e:
        raise HTTPException(status_code=e.response.status_code, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Gateway compare_prices error: {e}")


# ----- Compare flights -----
@app.post(
    "/compare_flights",
    response_model=FlightCompareResponse,
    dependencies=[Depends(require_api_key)],
)
async def compare_flights(req: FlightCompareRequest):
    if stub := _stub_if_test_mode(
        "compare_flights",
        FlightCompareResponse(success=True, results=[]),
    ):
        return stub

    try:
        return await _post_json(f"{SCRAPER_URL}/compare_flights", req.model_dump(), timeout=120)
    except httpx.HTTPStatusError as e:
        raise HTTPException(status_code=e.response.status_code, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Gateway compare_flights error: {e}")


# ----- Itinerary -----
@app.post("/itinerary", response_model=ItineraryResponse)
async def itinerary(req: ItineraryRequest):
    if stub := _stub_if_test_mode(
        "itinerary",
        ItineraryResponse(
            flights=[
                {"airline": "AgodaFlights Airways", "price": 5999.0, "source": "AgodaFlights", "link": "http://stub"},
                {"airline": "BookingFlights Airways", "price": 6099.0, "source": "BookingFlights", "link": "http://stub"},
                {"airline": "GoibiboFlights Airways", "price": 5799.0, "source": "GoibiboFlights", "link": "http://stub"},
                {"airline": "MakeMyTripFlights Airways", "price": 5899.0, "source": "MakeMyTripFlights", "link": "http://stub"},
            ],
            hotels=[
                {"service": "Agoda", "name": "Agoda Hotel", "price": 3200.0, "currency": "INR", "link": "http://stub"},
                {"service": "Booking", "name": "Booking Hotel", "price": 3500.0, "currency": "INR", "link": "http://stub"},
                {"service": "Goibibo", "name": "Goibibo Hotel", "price": 3000.0, "currency": "INR", "link": "http://stub"},
                {"service": "MakeMyTrip", "name": "MMT Hotel", "price": 3100.0, "currency": "INR", "link": "http://stub"},
            ],
            plan=[
                {"day": 1, "activities": ["Arrive and check in", "Evening beach walk", "Local seafood dinner"]},
                {"day": 2, "activities": ["Morning city tour", "Visit heritage museum", "Sunset cruise"]},
                {"day": 3, "activities": ["Shopping at local market", "Relax at spa", "Departure"]},
            ],
            fetched_at=datetime.utcnow().isoformat() + "Z"
        ),
    ):
        return stub

    try:
        flights = await _post_json(f"{SCRAPER_URL}/compare_flights", req.flight_request().model_dump(), timeout=120)
        hotels = await _post_json(f"{SCRAPER_URL}/compare_prices", req.hotel_request().model_dump(), timeout=120)

        plan_prompt = (
            f"Create a {req.duration_days}-day travel itinerary for {req.destination} starting {req.start_date}. "
            f"Use these flight options: {flights['results']} and these hotel options: {hotels['results']}. "
            f"Return JSON list of {{day, activities}}."
        )
        plan_reply = await _post_json(f"{LLM_URL}/chat", {"message": plan_prompt}, timeout=60)

        try:
            plan = json.loads(plan_reply.get("reply", "[]"))
        except Exception:
            plan = []

        return ItineraryResponse(
            flights=flights.get("results", []),
            hotels=hotels.get("results", []),
            plan=plan,
            fetched_at=datetime.utcnow().isoformat() + "Z"
        )

    except httpx.HTTPStatusError as e:
        raise HTTPException(status_code=e.response.status_code, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Gateway itinerary error: {e}")
