# common/schemas.py

from typing import Optional, List, Dict, Any
from datetime import date
from pydantic import BaseModel, Field, field_validator  # updated import

SCHEMA_VERSION = "1.1.0"

# ------------------------
# Health
# ------------------------
class HealthResponse(BaseModel):
    status: str = "ok"

# ------------------------
# Chat
# ------------------------
class ChatRequest(BaseModel):
    schema_version: str = Field(default=SCHEMA_VERSION)
    message: Optional[str] = None
    conversation: Optional[List[Dict[str, str]]] = None

class ChatResponse(BaseModel):
    schema_version: str = Field(default=SCHEMA_VERSION)
    reply: str
    failures: List[str] = Field(default_factory=list)

# ------------------------
# Suggest
# ------------------------
class Suggestion(BaseModel):
    city: str
    country: Optional[str] = None
    score: float
    top_spots: List[str] = Field(default_factory=list)

class SuggestResponse(BaseModel):
    schema_version: str = Field(default=SCHEMA_VERSION)
    items: List[Suggestion] = Field(default_factory=list)
    failures: List[str] = Field(default_factory=list)

# ------------------------
# Compare Prices
# ------------------------
class HotelOption(BaseModel):
    name: str
    price: str
    source: str
    rating: Optional[str] = None
    link: Optional[str] = None

class CompareRequest(BaseModel):
    schema_version: str = Field(
        default=SCHEMA_VERSION,
        description="Schema version for compatibility checks"
    )
    location: str
    checkin: date
    checkout: date
    guests: int
    from_location: Optional[str] = None
    to_location: Optional[str] = None

    @field_validator("guests")  # v2 style
    @classmethod
    def guests_must_be_positive(cls, v):
        if v < 1:
            raise ValueError("guests must be >= 1")
        return v

class CompareResponse(BaseModel):
    schema_version: str = Field(default=SCHEMA_VERSION)
    success: bool
    results: List[HotelOption] = Field(default_factory=list)
    failures: List[str] = Field(default_factory=list)
    error: Optional[str] = None

# ------------------------
# Verification
# ------------------------
class VerificationRequest(BaseModel):
    schema_version: str = Field(default=SCHEMA_VERSION)
    kind: str
    data: Dict[str, Any]

class VerificationResponse(BaseModel):
    schema_version: str = Field(default=SCHEMA_VERSION)
    ok: bool
    issues: Optional[List[str]] = Field(default_factory=list)
