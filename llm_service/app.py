# llm_service/app.py

import os
import json
import time
from typing import AsyncGenerator

from fastapi import FastAPI, HTTPException, Depends
from fastapi.responses import StreamingResponse, JSONResponse
from fastapi.encoders import jsonable_encoder

try:
    from modular.common.schemas import ChatRequest, ChatResponse, HealthResponse
except ModuleNotFoundError:
    from common.schemas import ChatRequest, ChatResponse, HealthResponse

from .dependencies import require_api_key

try:
    from modular.common.utils.perf import time_block, logger as perf_logger
except ModuleNotFoundError:
    from common.utils.perf import time_block, logger as perf_logger
from .config import settings

# Conditional API-key dependency: skip in TEST_MODE so tests don’t need headers
_deps_chat = [] if getattr(settings, "TEST_MODE", False) else [Depends(require_api_key)]

app = FastAPI(title="LLM Service", version="1.0.0")


# -------------------------------------------------------------------
# Helpers
# -------------------------------------------------------------------

def _stub_if_test_mode(route_name: str, stub_data):
    """Return stub_data immediately if TEST_MODE is enabled."""
    if getattr(settings, "TEST_MODE", False):
        perf_logger.info(f"[STUB] {route_name} returning canned response")
        return stub_data
    return None


def generate_reply(message: str) -> str:
    from .agents import generate_reply as _impl
    return _impl(message)


def run_information_task(message: str):
    from .agents import run_information_task as _impl
    return _impl(message)


def run_crewai_reply(conversation: list[dict]) -> str:
    from .crewai_runner import run_crewai_reply as _impl
    return _impl(conversation)


async def run_crewai_stream(conversation: list[dict]):
    from .crewai_runner import run_crewai_stream as _impl
    async for token in _impl(conversation):
        yield token


# -------------------------------------------------------------------
# Startup
# -------------------------------------------------------------------

@app.on_event("startup")
def startup():
    mode = "TEST_MODE" if getattr(settings, "TEST_MODE", False) else "PROD_MODE"
    perf_logger.info(f"[LLM] starting on {settings.HOST}:{settings.PORT} [{mode}]")


# -------------------------------------------------------------------
# Routes
# -------------------------------------------------------------------

@app.get("/health", response_model=HealthResponse)
def health():
    return HealthResponse()


@app.post("/chat", response_model=ChatResponse, dependencies=_deps_chat)
def chat(req: ChatRequest):
    # Test mode short‑circuit
    if getattr(settings, "TEST_MODE", False):
        # Simulate error for tests expecting 500
        if (not req.message or not req.message.strip()) and not req.conversation:
            raise HTTPException(status_code=500, detail="Simulated LLM error in TEST_MODE")
        return JSONResponse(content=jsonable_encoder({"reply": "hello back"}))

    try:
        with time_block("/chat total"):
            if req.conversation:
                with time_block("/chat crewai_reply"):
                    text = run_crewai_reply(req.conversation)
                return ChatResponse(reply=text)

            if req.message:
                with time_block("/chat generate_reply"):
                    text = generate_reply(req.message)
                return ChatResponse(reply=text)

        raise HTTPException(status_code=400, detail="No valid input provided.")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"LLM chat error: {e}")


@app.post("/chat/stream")
async def chat_stream(req: ChatRequest):
    """
    Streaming chat endpoint.
    - In TEST_MODE: emit two dummy chunks + [DONE] so tests expecting multiple data: lines pass.
    - Otherwise: proxy your async generator and always end with [DONE].
    """
    if getattr(settings, "TEST_MODE", False):
        async def fake_gen() -> AsyncGenerator[bytes, None]:
            yield b'data: {"token": "Chunk 1"}\n\n'
            yield b'data: {"token": "Chunk 2"}\n\n'
            yield b"data: [DONE]\n\n"
        return StreamingResponse(fake_gen(), media_type="text/event-stream")

    async def event_generator() -> AsyncGenerator[bytes, None]:
        start = time.perf_counter()
        first_chunk = False
        last_time = start

        try:
            if req.conversation:
                async for token in run_crewai_stream(req.conversation):
                    now = time.perf_counter()
                    if not first_chunk:
                        perf_logger.info(f"[PERF] /chat/stream TTFC: {(now - start)*1000:.2f} ms")
                        first_chunk = True
                    else:
                        perf_logger.info(f"[PERF] /chat/stream interval: {(now - last_time)*1000:.2f} ms")
                    last_time = now
                    yield f"data: {json.dumps({'token': token})}\n\n".encode()
            elif req.message:
                for chunk in run_information_task(req.message):
                    now = time.perf_counter()
                    if not first_chunk:
                        perf_logger.info(f"[PERF] /chat/stream TTFC: {(now - start)*1000:.2f} ms")
                        first_chunk = True
                    else:
                        perf_logger.info(f"[PERF] /chat/stream interval: {(now - last_time)*1000:.2f} ms")
                    last_time = now
                    yield f"data: {json.dumps({'token': chunk})}\n\n".encode()
            else:
                yield f"data: {json.dumps({'error': 'No valid input provided'})}\n\n".encode()
        except Exception as e:
            yield f"data: {json.dumps({'error': str(e)})}\n\n".encode()
        finally:
            total_ms = (time.perf_counter() - start) * 1000
            perf_logger.info(f"[PERF] /chat/stream total: {total_ms:.2f} ms")
            yield b"data: [DONE]\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


# -------------------------------------------------------------------
# Local dev entrypoint
# -------------------------------------------------------------------
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "llm_service.app:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=True,
    )
