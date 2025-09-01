# verification_service/app.py

import os
from fastapi import FastAPI, Depends, Header, HTTPException
from common.schemas import HealthResponse, VerificationRequest, VerificationResponse
from common.logging import time_block   # ✅ added import
from modular.llm_service.dependencies import require_api_key
from .verifier import verify_chat_reply, verify_suggest_response
from .config import settings

def _load_dotenv(path: str = ".env"):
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

app = FastAPI(title="Verification Service", version="1.0.0")

@app.on_event("startup")
def startup():
    mode = "TEST_MODE" if False else "PROD_MODE"  # explicit, this service doesn't use TEST_MODE
    print(f"[verification_service] starting on {settings.HOST}:{settings.PORT} [{mode}]")

@app.get("/health", response_model=HealthResponse)
def health():
    return HealthResponse()

@app.post("/verify", response_model=VerificationResponse)
def verify(req: VerificationRequest, x_api_key: str = Header(default=None, alias="x-api-key")):
    if x_api_key != settings.INTERNAL_API_KEY:
        # tests accept 401 or 403
        raise HTTPException(status_code=401, detail="unauthorized")

    kind = req.kind.lower().strip()
    if kind == "chat_reply":
        ok, issues = verify_chat_reply(req.data)
    elif kind == "suggest_response":
        ok, issues = verify_suggest_response(req.data)
    else:
        ok, issues = False, [f"unknown kind: {req.kind}"]
    return VerificationResponse(ok=ok, issues=issues)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("verification_service.app:app", host=settings.HOST, port=settings.PORT, reload=True)
