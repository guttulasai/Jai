# gateway_service/config.py

from typing import Optional

try:
    from pydantic import BaseSettings
except Exception as e:
    raise ImportError("pydantic is required for gateway_service.config") from e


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
    PORT: int = 8000

    # Downstream service URLs
    SCRAPER_URL: str = "http://localhost:8001"
    LLM_URL: str = "http://localhost:8002"

    # Test mode flag to bypass real network calls
    TEST_MODE: bool = True

    class Config:
        case_sensitive = True
        env_prefix = ""


_load_dotenv()
settings = Settings()
