# modular/gateway_service/app.py

import asyncio
from typing import Optional, AsyncIterator

import httpx
from fastapi import FastAPI, HTTPException, Query, Depends
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware

from common.logging import time_block, get_perf_logger
from modular.llm_service.dependencies import require_api_key

from common.schemas import (
    ChatRequest,
    ChatResponse,
    CompareRequest,
    CompareResponse,
    SuggestResponse,
    HealthResponse,
    VerificationRequest,
    VerificationResponse,
)
from .config import settings

app = FastAPI(title="Gateway Service", version="1.0.0")

# CORS config (fallback to "*" if not provided in settings)
allow_origins = getattr(settings, "CORS_ORIGINS", ["*"])
app.add_middleware(
    CORSMiddleware,
    allow_origins=allow_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Resolve downstream URLs from settings with safe fallbacks
LLM_URL = getattr(settings, "LLM_URL", "http://127.0.0.1:8011")
SCRAPER_URL = getattr(settings, "SCRAPER_URL", "http://127.0.0.1:8012")
VERIFIER_URL = getattr(settings, "VERIFIER_URL", getattr(settings, "VERIFICATION_SERVICE_URL", "http://127.0.0.1:8013"))

# ------------------------
# Startup logging
# ------------------------
@app.on_event("startup")
async def on_startup():
    mode = "TEST_MODE" if getattr(settings, "TEST_MODE", False) else "PROD_MODE"
    get_perf_logger().info(f"gateway_service starting on {settings.HOST}:{settings.PORT} [{mode}]")
    get_perf_logger().info(f"Upstreams → LLM: {LLM_URL}, SCRAPER: {SCRAPER_URL}, VERIFIER: {VERIFIER_URL}")

# ------------------------
# Health check
# ------------------------
@app.get("/health", response_model=HealthResponse)
async def health():
    return HealthResponse()

# ------------------------
# HTTP helpers
# ------------------------
async def _post_json(url: str, payload: dict, timeout: float = 20.0, headers: Optional[dict] = None) -> dict:
    async with httpx.AsyncClient(timeout=timeout) as client:
        r = await client.post(url, json=payload, headers=headers or {})
        r.raise_for_status()
        return r.json()

async def _get_json(url: str, params: Optional[dict] = None, timeout: float = 20.0, headers: Optional[dict] = None) -> dict:
    async with httpx.AsyncClient(timeout=timeout) as client:
        r = await client.get(url, params=params or {}, headers=headers or {})
        r.raise_for_status()
        return r.json()

def _internal_headers() -> dict:
    # If you want to propagate internal auth to downstreams, expose INTERNAL_API_KEY via env/config and set here.
    key = getattr(settings, "INTERNAL_API_KEY", None)
    return {"X-API-Key": key} if key else {}

# ------------------------
# Chat (non-streaming)
# ------------------------
@app.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    try:
        with time_block("chat.total"):
            with time_block("chat.llm_call"):
                llm_data = await _post_json(f"{LLM_URL}/chat", req.model_dump(), headers=_internal_headers())
            reply = llm_data.get("reply", "").strip()

            with time_block("chat.verify_call"):
                ver = VerificationResponse(**await _post_json(
                    f"{VERIFIER_URL}/verify",
                    VerificationRequest(kind="chat_reply", data={"reply": reply}).model_dump(),
                    headers=_internal_headers(),
                ))
            if not ver.ok:
                issues = "; ".join(ver.issues) if ver.issues else "unspecified"
                reply = f"[Adjusted for quality: {issues}] {reply}".strip()

        return ChatResponse(reply=reply)
    except httpx.HTTPStatusError as e:
        raise HTTPException(status_code=e.response.status_code, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Gateway chat error: {e}")

# ------------------------
# Chat (streaming)
# ------------------------
@app.post("/chat/stream")
async def chat_stream(req: ChatRequest):
    llm_url = f"{LLM_URL}/chat/stream"

    async def gen() -> AsyncIterator[bytes]:
        with time_block("chat_stream.total"):
            async with httpx.AsyncClient(timeout=None) as client:
                async with client.stream("POST", llm_url, json=req.model_dump(), headers=_internal_headers()) as r:
                    r.raise_for_status()
                    first = True
                    async for chunk in r.aiter_bytes():
                        if first:
                            get_perf_logger().info("chat_stream.TTFC reached")
                            first = False
                        yield chunk

    return StreamingResponse(gen(), media_type="text/event-stream")

# ------------------------
# Travel suggest
# ------------------------
@app.get("/travel/suggest", response_model=SuggestResponse)
async def suggest(query: str = Query(..., min_length=1)):
    try:
        with time_block("suggest.total"):
            with time_block("suggest.scraper_call"):
                sugg_data = await _get_json(f"{SCRAPER_URL}/suggest", params={"query": query})
            try:
                with time_block("suggest.verify_call"):
                    await _post_json(
                        f"{VERIFIER_URL}/verify",
                        VerificationRequest(kind="suggest_response", data=sugg_data).model_dump(),
                        headers=_internal_headers(),
                    )
            except Exception:
                pass
        return SuggestResponse(**sugg_data)
    except httpx.HTTPStatusError as e:
        raise HTTPException(status_code=e.response.status_code, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Gateway suggest error: {e}")

# ------------------------
# Compare prices
# ------------------------
# Keep API key check as-is; downstream may also require internal auth.
@app.post("/compare_prices", response_model=CompareResponse, dependencies=[Depends(require_api_key)])
async def compare_prices(req: CompareRequest):
    url = f"{SCRAPER_URL}/compare_prices"
    try:
        with time_block("compare_prices.total"):
            async with httpx.AsyncClient(timeout=120) as client:
                r = await client.post(url, json=req.model_dump(), headers=_internal_headers())
                r.raise_for_status()
                return r.json()
    except httpx.HTTPStatusError as e:
        raise HTTPException(status_code=e.response.status_code, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Gateway compare_prices error: {e}")

# ------------------------
# Local dev entrypoint
# ------------------------
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("gateway_service.app:app", host=settings.HOST, port=settings.PORT, reload=True)
