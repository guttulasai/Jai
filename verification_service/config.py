# verification_service/config.py

import os
from typing import Optional

try:
    # pydantic v1
    from pydantic import BaseSettings
except Exception as e:  # fallback if pydantic is missing/misrouted
    raise ImportError("pydantic is required for verification_service.config") from e


def _load_dotenv(path: Optional[str] = None) -> None:
    """
    Load environment variables from a .env file when available.

    Tests may monkeypatch this to a no-op or inject a custom path.
    This function is intentionally lightweight and safe to call at import time.
    """
    try:
        from dotenv import load_dotenv  # optional dependency
    except Exception:
        return
    load_dotenv(dotenv_path=path, override=False)


class Settings(BaseSettings):
    # Service bind
    HOST: str = "127.0.0.1"
    PORT: int = 8013

    # Auth
    INTERNAL_API_KEY: str = "test-key"

    # Verification rule settings
    MIN_REPLY_LENGTH: int = 3
    MAX_REPLY_LENGTH: int = 2000
    MAX_TOP_SPOTS: int = 10

    class Config:
        case_sensitive = True  # match exact env var names
        env_prefix = ""        # read HOST, PORT, etc. directly from environment


# Allow tests to intercept dotenv loading
_load_dotenv()

# Instantiate once at module import so tests can `importlib.reload(cfg)` to refresh from env
settings = Settings()
