# llm_service/app.py

import os
import json
import time
from typing import AsyncGenerator

from fastapi import FastAPI, HTTPException, Depends
from fastapi.responses import StreamingResponse

from common.schemas import ChatRequest, ChatResponse, HealthResponse
from modular.llm_service.dependencies import require_api_key
from modular.common.utils.perf import time_block, logger as perf_logger
from .config import settings  # <-- wire config

# Lightweight wrappers to avoid heavy imports at module import time.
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
    async for t in _impl(conversation):
        yield t

# Conditional API key dependency (tests don't send headers)
_deps_chat = [] if getattr(settings, "TEST_MODE", False) else [Depends(require_api_key)]

app = FastAPI(title="LLM Service", version="1.0.0")

@app.on_event("startup")
def startup():
    mode = "TEST_MODE" if getattr(settings, "TEST_MODE", False) else "PROD_MODE"
    perf_logger.info(f"[LLM] starting on {settings.HOST}:{settings.PORT} [{mode}]")

@app.get("/health", response_model=HealthResponse)
def health():
    return HealthResponse()

@app.post("/chat", response_model=ChatResponse, dependencies=_deps_chat)
def chat(req: ChatRequest):
    """
    Non‑streaming path.
    """
    try:
        with time_block("/chat total"):
            if hasattr(req, "conversation") and req.conversation:
                with time_block("/chat crewai_reply"):
                    result_text = run_crewai_reply(req.conversation)
                return ChatResponse(reply=result_text)

            if hasattr(req, "message") and req.message:
                with time_block("/chat generate_reply"):
                    reply = generate_reply(req.message)
                return ChatResponse(reply=reply)

        raise HTTPException(status_code=400, detail="No valid input provided.")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"LLM chat error: {e}")

@app.post("/chat/stream")
async def chat_stream(req: ChatRequest):
    """
    Streaming path for live Agent output.
    """
    async def event_generator() -> AsyncGenerator[bytes, None]:
        start = time.perf_counter()
        first_chunk_sent = False
        last_chunk_time = start
        try:
            if hasattr(req, "conversation") and req.conversation:
                async for token in run_crewai_stream(req.conversation):
                    now = time.perf_counter()
                    if not first_chunk_sent:
                        perf_logger.info(f"[PERF] /chat/stream TTFC: {(now - start)*1000:.2f} ms")
                        first_chunk_sent = True
                    else:
                        perf_logger.info(f"[PERF] /chat/stream chunk interval: {(now - last_chunk_time)*1000:.2f} ms")
                    last_chunk_time = now
                    yield f"data: {json.dumps({'token': token})}\n\n".encode("utf-8")
            elif hasattr(req, "message") and req.message:
                for chunk in run_information_task(req.message):
                    now = time.perf_counter()
                    if not first_chunk_sent:
                        perf_logger.info(f"[PERF] /chat/stream TTFC: {(now - start)*1000:.2f} ms")
                        first_chunk_sent = True
                    else:
                        perf_logger.info(f"[PERF] /chat/stream chunk interval: {(now - last_chunk_time)*1000:.2f} ms")
                    last_chunk_time = now
                    yield f"data: {json.dumps({'token': chunk})}\n\n".encode("utf-8")
            else:
                yield f"data: {json.dumps({'error': 'No valid input provided'})}\n\n".encode("utf-8")
        except Exception as e:
            yield f"data: {json.dumps({'error': str(e)})}\n\n".encode("utf-8")
        finally:
            total = (time.perf_counter() - start) * 1000
            perf_logger.info(f"[PERF] /chat/stream total: {total:.2f} ms")

    return StreamingResponse(event_generator(), media_type="text/event-stream")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "llm_service.app:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=True
    )
