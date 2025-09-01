# modular/gateway_service/app.py

import asyncio
from typing import Optional, AsyncIterator

import httpx
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware

from common.schemas import (
    ChatRequest,
    ChatResponse,
    CompareRequest,
    CompareResponse,
    SuggestResponse,
    HealthResponse,
    VerificationRequest,
    VerificationResponse
)
from .config import settings

app = FastAPI(title="Gateway Service", version="1.0.0")

# CORS config
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ------------------------
# Health check
# ------------------------
@app.get("/health", response_model=HealthResponse)
async def health():
    return HealthResponse()

# ------------------------
# HTTP helpers
# ------------------------
async def _post_json(url: str, payload: dict, timeout: float = 20.0) -> dict:
    async with httpx.AsyncClient(timeout=timeout) as client:
        r = await client.post(url, json=payload)
        r.raise_for_status()
        return r.json()

async def _get_json(url: str, params: Optional[dict] = None, timeout: float = 20.0) -> dict:
    async with httpx.AsyncClient(timeout=timeout) as client:
        r = await client.get(url, params=params or {})
        r.raise_for_status()
        return r.json()

# ------------------------
# Chat (non-streaming)
# ------------------------
@app.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    """Non-streaming chat with verifier step."""
    try:
        # Send request to LLM
        llm_data = await _post_json(f"{settings.LLM_URL}/chat", req.model_dump())
        reply = llm_data.get("reply", "").strip()

        # Verify reply
        ver = VerificationResponse(**await _post_json(
            f"{settings.VERIFIER_URL}/verify",
            VerificationRequest(kind="chat_reply", data={"reply": reply}).model_dump()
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
    """Proxy SSE stream from LLM service to client."""
    llm_url = f"{settings.LLM_URL}/chat/stream"

    async def gen() -> AsyncIterator[bytes]:
        async with httpx.AsyncClient(timeout=None) as client:
            async with client.stream("POST", llm_url, json=req.model_dump()) as r:
                r.raise_for_status()
                async for chunk in r.aiter_bytes():
                    yield chunk

    return StreamingResponse(gen(), media_type="text/event-stream")

# ------------------------
# Travel suggest
# ------------------------
@app.get("/travel/suggest", response_model=SuggestResponse)
async def suggest(query: str = Query(..., min_length=1)):
    try:
        # Get travel suggestions
        sugg_data = await _get_json(f"{settings.SCRAPER_URL}/suggest", params={"query": query})

        # Soft-verify suggestions (non-blocking)
        try:
            await _post_json(
                f"{settings.VERIFIER_URL}/verify",
                VerificationRequest(kind="suggest_response", data=sugg_data).model_dump()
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
@app.post("/compare_prices", response_model=CompareResponse)
async def compare_prices(req: CompareRequest):
    """Aggregate real scrapes from scraper_service."""
    url = f"{settings.SCRAPER_URL}/compare_prices"
    try:
        async with httpx.AsyncClient(timeout=120) as client:
            r = await client.post(url, json=req.model_dump())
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
    uvicorn.run("gateway_service.app:app", host="127.0.0.1", port=8010, reload=True)
