# llm_service/app.py

import os
import json
from typing import AsyncGenerator

from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse

from common.schemas import ChatRequest, ChatResponse, HealthResponse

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

def _load_dotenv(path: str = ".env"):
    """Load .env variables into os.environ if not already set."""
    if not os.path.exists(path):
        return
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())

_load_dotenv()

app = FastAPI(title="LLM Service", version="1.0.0")

# ------------------------
# Health check
# ------------------------
@app.get("/health", response_model=HealthResponse)
def health():
    return HealthResponse()

# ------------------------
# Chat (non-streaming)
# ------------------------
@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    """
    Non‑streaming path.
    - If `conversation` is provided, run CrewAI conversation flow.
    - If `message` is provided (legacy), run hybrid generate_reply logic.
    """
    try:
        if hasattr(req, "conversation") and req.conversation:
            # CrewAI conversation handling
            result_text = run_crewai_reply(req.conversation)
            return ChatResponse(reply=result_text)

        if hasattr(req, "message") and req.message:
            reply = generate_reply(req.message)
            return ChatResponse(reply=reply)

        raise HTTPException(status_code=400, detail="No valid input provided.")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"LLM chat error: {e}")

# ------------------------
# Chat (streaming)
# ------------------------
@app.post("/chat/stream")
async def chat_stream(req: ChatRequest):
    """
    Streaming path for live Agent output.
    - If `conversation` is provided, stream CrewAI conversation tokens.
    - If `message` is provided (legacy), stream run_information_task output.
    """
    async def event_generator() -> AsyncGenerator[bytes, None]:
        try:
            if hasattr(req, "conversation") and req.conversation:
                async for token in run_crewai_stream(req.conversation):
                    yield f"data: {json.dumps({'token': token})}\n\n".encode("utf-8")
            elif hasattr(req, "message") and req.message:
                for chunk in run_information_task(req.message):
                    yield f"data: {json.dumps({'token': chunk})}\n\n".encode("utf-8")
            else:
                yield f"data: {json.dumps({'error': 'No valid input provided'})}\n\n".encode("utf-8")
        except Exception as e:
            yield f"data: {json.dumps({'error': str(e)})}\n\n".encode("utf-8")

    return StreamingResponse(event_generator(), media_type="text/event-stream")

# ------------------------
# Local dev entrypoint
# ------------------------
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "llm_service.app:app",
        host=os.getenv("HOST", "127.0.0.1"),
        port=int(os.getenv("PORT", "8011")),
        reload=True
    )
