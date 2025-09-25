# tests/conftest.py

import os
import sys
from pathlib import Path
import pytest
from fastapi.testclient import TestClient  # ✅ added for client fixture
from dotenv import load_dotenv

# --- Ensure both repo root (parent of "modular") and "modular" are on sys.path ---
TESTS_DIR = Path(__file__).resolve().parent
MODULAR_DIR = TESTS_DIR.parent            # .../modular
REPO_ROOT = MODULAR_DIR.parent            # .../<repo-root>

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(MODULAR_DIR) not in sys.path:
    sys.path.insert(0, str(MODULAR_DIR))


load_dotenv()

# --- Safe defaults for test runs (stub mode, non-secret key) ---
os.environ.setdefault("USE_LIVE_SCRAPERS", "0")
os.environ.setdefault("INTERNAL_API_KEY", "test-key")

# --- Debug: show final value after defaults applied ---
print(f"[conftest] USE_LIVE_SCRAPERS={os.getenv('USE_LIVE_SCRAPERS')}")

# --- Import settings with dual-path fallback ---
try:
    from verification_service.config import settings
except ModuleNotFoundError:
    from modular.verification_service.config import settings  # fallback when running from repo root

# --- Existing fixtures ---
@pytest.fixture
def sample_request():
    return {
        "location": "Goa",
        "checkin": "2025-09-01",
        "checkout": "2025-09-05",
        "guests": 2,
    }

@pytest.fixture
def api_headers():
    """Headers containing the internal API key for /verify calls."""
    return {"x-api-key": settings.INTERNAL_API_KEY}

# --- New fixture for FastAPI TestClient ---
@pytest.fixture
def client():
    """
    Provides a TestClient for the scraper_service FastAPI app.
    This allows tests to call endpoints without running a live server.
    """
    from scraper_service.app import app
    return TestClient(app)
