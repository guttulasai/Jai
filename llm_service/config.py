# llm_service/config.py

from typing import Optional
import os
# Field is available in both v1 and v2 from pydantic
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
    HOST: str = "127.0.0.1"
    PORT: int = 8011

    # Model/runtime config
    MODEL_NAME: str = "gpt-test"
    MAX_TOKENS: int = 512

    # Test mode flag to bypass real LLM calls
    TEST_MODE: bool = True

    # Internal API key for service-to-service calls (safe default + env override)
    INTERNAL_API_KEY: str = Field(default="super-secret-key", env="INTERNAL_API_KEY")

    class Config:
        case_sensitive = True
        env_prefix = ""


# Load a .env that sits alongside this file, if present
_load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))
settings = Settings()
