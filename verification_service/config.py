# verification_service/config.py

import os
from typing import Optional

# Dual-compatibility for BaseSettings
try:
    # Pydantic v2+
    from pydantic_settings import BaseSettings
except ImportError:
    # Pydantic v1.x
    from pydantic import BaseSettings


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
        case_sensitive = True
        env_prefix = ""


# Load a .env that sits alongside this file, if present
_load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))

# Instantiate once at module import so tests can `importlib.reload(cfg)` to refresh from env
settings = Settings()
