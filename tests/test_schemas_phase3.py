# tests/test_schemas_phase3.py

import sys
from pathlib import Path
from datetime import date

import pytest

# Ensure the project root is on sys.path so "modular" can be imported
ROOT_DIR = Path(__file__).resolve().parents[2]  # go up from tests/ to project root
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

try:
    from modular.common import schemas
except ModuleNotFoundError:
    from common import schemas


def test_schema_version_defaults():
    assert schemas.ChatRequest().schema_version == "1.1.0"
    assert schemas.ChatResponse(reply="ok").schema_version == "1.1.0"
    assert schemas.SuggestResponse().schema_version == "1.1.0"
    assert schemas.CompareRequest(
        location="X", checkin=date.today(), checkout=date.today(), guests=1
    ).schema_version == "1.1.0"


def test_compare_request_date_validation():
    # Valid date objects
    schemas.CompareRequest(
        location="X", checkin=date.today(), checkout=date.today(), guests=1
    )
    # Valid ISO string should also work (Pydantic auto-parses)
    schemas.CompareRequest(
        location="X", checkin="2025-09-01", checkout=date.today(), guests=1
    )
    # Invalid string should fail
    with pytest.raises(ValueError):
        schemas.CompareRequest(
            location="X", checkin="not-a-date", checkout=date.today(), guests=1
        )


def test_failures_default_empty():
    assert schemas.ChatResponse(reply="ok").failures == []
    assert schemas.SuggestResponse().failures == []
    assert schemas.CompareResponse(success=True).failures == []
