# gateway_service/config.py

import os
from typing import List
from pydantic_settings import BaseSettings

def _load_dotenv(path: str = ".env"):
    """Lightweight .env loader without external dependencies."""
    if not os.path.exists(path):
        return
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())

# Load .env before Pydantic reads env vars
_load_dotenv()

class Settings(BaseSettings):
    # Core service host/port
    HOST: str = os.getenv("HOST", "0.0.0.0")
    PORT: int = int(os.getenv("PORT", "8010"))

    # Service URLs (canonical names)
    LLM_SERVICE_URL: str = os.getenv("LLM_SERVICE_URL") or os.getenv("LLM_URL", "http://127.0.0.1:8011")
    SCRAPER_SERVICE_URL: str = os.getenv("SCRAPER_SERVICE_URL") or os.getenv("SCRAPER_URL", "http://127.0.0.1:8012")
    VERIFICATION_SERVICE_URL: str = os.getenv("VERIFICATION_SERVICE_URL") or os.getenv("VERIFIER_URL", "http://127.0.0.1:8013")

    # Aliases for backward compatibility
    @property
    def LLM_URL(self) -> str:
        return self.LLM_SERVICE_URL

    @property
    def SCRAPER_URL(self) -> str:
        return self.SCRAPER_SERVICE_URL

    @property
    def VERIFIER_URL(self) -> str:
        return self.VERIFICATION_SERVICE_URL

    # CORS
    CORS_ORIGINS: List[str] = [
        o.strip() for o in os.getenv("CORS_ORIGINS", "*").split(",") if o.strip()
    ]

    # Timeouts for outbound HTTP calls (in seconds)
    HTTP_TIMEOUT: int = int(os.getenv("HTTP_TIMEOUT", "10"))

settings = Settings()
