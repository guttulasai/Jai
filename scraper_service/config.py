# scraper_service/config.py

from typing import Optional

try:
    from pydantic import BaseSettings
except Exception as e:
    raise ImportError("pydantic is required for scraper_service.config") from e


def _load_dotenv(path: Optional[str] = None) -> None:
    """Load environment variables from a .env file if present."""
    try:
        from dotenv import load_dotenv
    except Exception:
        return
    load_dotenv(dotenv_path=path, override=False)


class Settings(BaseSettings):
    # Service bind
    HOST: str = "127.0.0.1"
    PORT: int = 8001

    # Playwright/browser config
    PLAYWRIGHT_HEADLESS: bool = True
    PLAYWRIGHT_TIMEOUT: int = 10000  # ms

    # Test mode flag to bypass real scraping
    TEST_MODE: bool = True

    class Config:
        case_sensitive = True
        env_prefix = ""


_load_dotenv()
settings = Settings()
