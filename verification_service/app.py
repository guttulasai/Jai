# modular/verification_service/app.py

import os
from fastapi import FastAPI, Header, HTTPException
try:
    from modular.common.schemas import HealthResponse, VerificationRequest, VerificationResponse
except ModuleNotFoundError:
    from common.schemas import HealthResponse, VerificationRequest, VerificationResponse
from .verifier import verify_chat_reply, verify_suggest_response
from .config import settings

# -------------------------------------------------------------------
# Helpers
# -------------------------------------------------------------------

def _stub_if_test_mode(route_name: str, stub_data):
    """Return stub_data immediately if TEST_MODE is enabled."""
    # This service doesn’t normally use TEST_MODE, but helper is here for consistency
    if getattr(settings, "TEST_MODE", False):
        print(f"[STUB] {route_name} returning canned response")
        return stub_data
    return None


def _load_dotenv(path: str = ".env"):
    """Load environment variables from a .env file if present."""
    if not os.path.exists(path):
        return
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())


# -------------------------------------------------------------------
# App setup
# -------------------------------------------------------------------

_load_dotenv()

app = FastAPI(title="Verification Service", version="1.0.0")


@app.on_event("startup")
def startup():
    mode = "TEST_MODE" if getattr(settings, "TEST_MODE", False) else "PROD_MODE"
    print(f"[verification_service] starting on {settings.HOST}:{settings.PORT} [{mode}]")


# -------------------------------------------------------------------
# Routes
# -------------------------------------------------------------------

@app.get("/health", response_model=HealthResponse)
def health():
    return HealthResponse()


@app.post("/verify", response_model=VerificationResponse)
def verify(req: VerificationRequest, x_api_key: str = Header(default=None, alias="x-api-key")):
    # API key enforcement
    if x_api_key != settings.INTERNAL_API_KEY:
        # Tests accept 401 or 403
        raise HTTPException(status_code=401, detail="unauthorized")

    kind = req.kind.lower().strip()
    if kind == "chat_reply":
        ok, issues = verify_chat_reply(req.data)
    elif kind == "suggest_response":
        ok, issues = verify_suggest_response(req.data)
    else:
        ok, issues = False, [f"unknown kind: {req.kind}"]

    return VerificationResponse(ok=ok, issues=issues)


# -------------------------------------------------------------------
# Local dev entrypoint
# -------------------------------------------------------------------
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "verification_service.app:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=True,
    )
