# tests/conftest.py
import sys
from pathlib import Path
import pytest

# --- Add project root to sys.path so top-level packages can be imported ---
ROOT_DIR = Path(__file__).resolve().parents[1]  # adjust if needed
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from verification_service.config import settings 

# --- Existing fixture ---
@pytest.fixture
def sample_request():
    return {
        "location": "Goa",
        "checkin": "2025-09-01",
        "checkout": "2025-09-05",
        "guests": 2
    }

@pytest.fixture
def api_headers():
    """Headers containing the internal API key for /verify calls."""
    return {"x-api-key": settings.INTERNAL_API_KEY}