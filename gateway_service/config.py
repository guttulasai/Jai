# gateway_service/config.py

from typing import Optional
import os

# Dual-compatibility for BaseSettings
try:
    # Pydantic v2+
    from pydantic_settings import BaseSettings
except ImportError:
    # Pydantic v1.x
    from pydantic import BaseSettings

# Field is available in both v1 and v2 from pydantic
from pydantic import Field


def _load_dotenv(path: Optional[str] = None) -> None:
    """Load environment variables from a .env file if present."""
    try:
        from dotenv import load_dotenv  # optional dependency
    except Exception:
        return
    load_dotenv(dotenv_path=path, override=False)


class Settings(BaseSettings):
    # Service bind
    HOST: str = "127.0.0.1"
    PORT: int = 8010

    # Downstream service URLs
    SCRAPER_URL: str = "http://localhost:8001"
    LLM_URL: str = "http://localhost:8002"
    VERIFIER_URL: str = "http://localhost:8003"

    # Internal API key for service-to-service calls (safe default + env override)
    INTERNAL_API_KEY: str = Field(default="test-key", env="INTERNAL_API_KEY")

    # Test/stub toggles
    TEST_MODE: bool = True
    USE_LIVE_SCRAPERS: int = 0  # 0=stub mode, 1=live

    class Config:
        case_sensitive = True
        env_prefix = ""


# Load a .env that sits alongside this file, if present
_load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))
settings = Settings()
