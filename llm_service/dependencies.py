# llm_service/dependencies.py

import os
from fastapi import Header, HTTPException, status
from dotenv import load_dotenv

# Load .env from llm_service folder
load_dotenv()

INTERNAL_API_KEY = os.getenv("INTERNAL_API_KEY")

if not INTERNAL_API_KEY:
    raise RuntimeError("INTERNAL_API_KEY environment variable is not set in .env")

def require_api_key(x_api_key: str = Header(..., alias="X-API-Key")):
    """
    Enforces API key authentication for internal service calls.
    Clients must send:  X-API-Key: <INTERNAL_API_KEY>
    """
    if x_api_key != INTERNAL_API_KEY:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API Key",
        )
