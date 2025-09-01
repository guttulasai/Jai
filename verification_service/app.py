# verification_service/app.py

import os
from fastapi import FastAPI
from common.schemas import HealthResponse, VerificationRequest, VerificationResponse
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

@app.get("/health", response_model=HealthResponse)
def health():
    return HealthResponse()

@app.post("/verify", response_model=VerificationResponse)
def verify(req: VerificationRequest):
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
