# scraper_service/config.py

from typing import Optional
import os
from pydantic import Field

# Dual-compatibility for BaseSettings
try:
    # Pydantic v2+
    from pydantic_settings import BaseSettings
except ImportError:
    # Pydantic v1.x
    from pydantic import BaseSettings


def _load_dotenv(path: Optional[str] = None) -> None:
    """Load environment variables from a .env file if present."""
    try:
        from dotenv import load_dotenv  # optional dependency
    except Exception:
        return
    load_dotenv(dotenv_path=path, override=False)


class Settings(BaseSettings):
    # Service bind
    SCRAPER_HOST: str = "127.0.0.1"
    SCRAPER_PORT: int = 8012

    # Playwright/browser config
    PLAYWRIGHT_HEADLESS: bool = True
    PLAYWRIGHT_TIMEOUT: int = 10000  # ms

    # External API key that scraper actually uses
    SERPER_API_KEY: str = Field(..., env="SERPER_API_KEY")

    # Test/stub toggles
    TEST_MODE: bool = True
    USE_LIVE_SCRAPERS: int = 0  # 0=stub mode, 1=live

    class Config:
        case_sensitive = True
        env_prefix = ""
        


# Load a .env that sits alongside this file, if present
_load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))
settings = Settings()
