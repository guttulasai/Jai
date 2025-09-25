# common/schemas.py

from typing import Optional, List, Dict, Any
from datetime import date, datetime, timedelta
from pydantic import BaseModel, Field, AnyHttpUrl, validator, model_validator
from pydantic.config import ConfigDict  # ✅ for populate_by_name

SCHEMA_VERSION = "1.1.0"


# -------------------------
# Health
# -------------------------
class HealthResponse(BaseModel):
    status: str = "ok"


# -------------------------
# Chat
# -------------------------
class ChatRequest(BaseModel):
    schema_version: str = Field(default=SCHEMA_VERSION)
    message: Optional[str] = None
    conversation: Optional[List[Dict[str, str]]] = None


class ChatResponse(BaseModel):
    schema_version: str = Field(default=SCHEMA_VERSION)
    reply: str
    failures: List[str] = Field(default_factory=list)


# -------------------------
# Suggest
# -------------------------
class Suggestion(BaseModel):
    city: str
    country: Optional[str] = None
    score: float
    top_spots: List[str] = Field(default_factory=list)


class ResponseMeta(BaseModel):
    source: str
    fetched_at: datetime
    cache_hit: bool = False

    model_config = ConfigDict(json_encoders={datetime: lambda v: v.isoformat()})


class SuggestResponse(BaseModel):
    schema_version: str = Field(default=SCHEMA_VERSION)
    items: List[Suggestion] = Field(default_factory=list)
    failures: List[str] = Field(default_factory=list)
    meta: Optional[ResponseMeta] = None


# -------------------------
# Compare Prices (Hotels)
# -------------------------
class HotelOption(BaseModel):
    service: Optional[str] = None
    name: Optional[str] = Field(default=None, alias="name")
    price: float
    currency: Optional[str] = None
    # Accept both 'url' and 'link' in input
    url: Optional[AnyHttpUrl] = Field(default=None, alias="link")
    rating: Optional[str] = None

    model_config = ConfigDict(populate_by_name=True)

    @model_validator(mode="before")
    def fill_name_from_service_and_link(cls, data: dict):
        if not data.get("name") and data.get("service"):
            data["name"] = data["service"]
        if "link" in data and "url" not in data:
            data["url"] = data["link"]
        return data

    @validator("price", pre=True)
    def parse_price(cls, v):
        if isinstance(v, str):
            cleaned = "".join(ch for ch in v if ch.isdigit() or ch == ".")
            return float(cleaned) if cleaned else None
        return v

    @property
    def source(self) -> Optional[str]:
        base = self.service or self.name
        if base and "-stub-hotel" in base:
            return base.split("-stub-hotel")[0].title()
        return base

    @property
    def link(self) -> Optional[str]:
        return str(self.url) if self.url else None


class CompareRequest(BaseModel):
    """Unified request schema for hotel and flight comparisons."""
    schema_version: str = Field(default=SCHEMA_VERSION)

    # Hotels
    location: Optional[str] = Field(
        default=None,
        alias="destination",
        description="Location for the price comparison (hotels)",
        json_schema_extra={"deprecated": True},
    )
    city: Optional[str] = None
    country: Optional[str] = None

    # Common dates/guests
    checkin: date
    checkout: date
    guests: int
    rooms: int = 1  # ✅ added for clarity and defaults

    # Flights
    origin: Optional[str] = Field(
        default=None,
        alias="from_location",
        description="Origin airport/city code for flights"
    )
    destination: Optional[str] = Field(
        default=None,
        alias="to_location",
        description="Destination airport/city code for flights"
    )

    model_config = ConfigDict(populate_by_name=True)

    @validator("guests")
    def guests_must_be_positive(cls, v):
        if v < 1:
            raise ValueError("guests must be >= 1")
        return v

    @validator("rooms")
    def rooms_must_be_positive(cls, v):
        if v < 1:
            raise ValueError("rooms must be >= 1")
        return v

    @validator("location", always=True)
    def build_location(cls, v, values):
        if v:
            return v
        city = values.get("city")
        country = values.get("country")
        if city and country:
            return f"{city}, {country}"
        if city:
            return city
        raise ValueError("Field 'destination' (or city) must be provided")


class CompareResponse(BaseModel):
    schema_version: str = Field(default=SCHEMA_VERSION)
    success: bool = True
    results: List[HotelOption] = Field(default_factory=list)
    failures: List[str] = Field(default_factory=list)
    error: Optional[str] = None
    meta: Optional[ResponseMeta] = None


# -------------------------
# Compare Flights
# -------------------------
class FlightOption(BaseModel):
    airline: str
    price: float
    source: str
    link: Optional[AnyHttpUrl] = None

    @validator("price", pre=True)
    def parse_price(cls, v):
        if isinstance(v, str):
            cleaned = "".join(ch for ch in v if ch.isdigit() or ch == ".")
            return float(cleaned) if cleaned else None
        return v


class FlightCompareRequest(BaseModel):
    schema_version: str = Field(default=SCHEMA_VERSION)
    origin: str
    destination: str
    date: date
    passengers: int = 1

    @validator("passengers")
    def passengers_must_be_positive(cls, v):
        if v < 1:
            raise ValueError("passengers must be >= 1")
        return v


class FlightCompareResponse(BaseModel):
    schema_version: str = Field(default=SCHEMA_VERSION)
    success: bool = True
    results: List[FlightOption] = Field(default_factory=list)
    failures: List[str] = Field(default_factory=list)


# -------------------------
# Itinerary
# -------------------------
class DayPlan(BaseModel):
    day: int
    activities: List[str]


class ItineraryRequest(BaseModel):
    origin: str
    destination: str
    start_date: date
    duration_days: int
    guests: int

    def flight_request(self) -> FlightCompareRequest:
        return FlightCompareRequest(
            origin=self.origin,
            destination=self.destination,
            date=self.start_date,
            passengers=self.guests
        )

    def hotel_request(self) -> CompareRequest:
        return CompareRequest(
            location=self.destination,
            checkin=self.start_date,
            checkout=self.start_date + timedelta(days=self.duration_days),
            guests=self.guests,
            rooms=1
        )


class ItineraryResponse(BaseModel):
    flights: List[FlightOption]
    hotels: List[HotelOption]
    plan: List[DayPlan]
    fetched_at: str


# -------------------------
# Verification
# -------------------------
class VerificationRequest(BaseModel):
    schema_version: str = Field(default=SCHEMA_VERSION)
    kind: str
    data: Dict[str, Any]


class VerificationResponse(BaseModel):
    schema_version: str = Field(default=SCHEMA_VERSION)
    ok: bool
    issues: Optional[List[str]] = Field(default_factory=list)
