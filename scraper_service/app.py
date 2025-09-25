# scraper_service/app.py

import os
from datetime import datetime
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
try: 
    from modular.common.logging import get_perf_logger
except ModuleNotFoundError:
    from common.logging import get_perf_logger
try:
    from modular.scraper_service import compare_flights
except ModuleNotFoundError:
    from scraper_service import compare_flights
try:
    from modular.common.schemas import FlightCompareRequest, FlightCompareResponse
except ModuleNotFoundError:
    from common.schemas import FlightCompareRequest, FlightCompareResponse

log = get_perf_logger()

try: 
    from modular.common.schemas import (
    HealthResponse,
    CompareRequest,
    CompareResponse,
    SuggestResponse,
    Suggestion,
)
except ModuleNotFoundError:
    from common.schemas import (
    HealthResponse,
    CompareRequest,
    CompareResponse,
    SuggestResponse,
    Suggestion,
)
try:
    from modular.common.utils.perf import time_block
except ModuleNotFoundError:
    from common.utils.perf import time_block
from .config import settings
from . import compare

# Import scrapers for /suggest
try:
    from modular.scraper_service.scrapers.agoda import AgodaScraper
except ModuleNotFoundError:
    from scraper_service.scrapers.agoda import AgodaScraper

try:
    from modular.scraper_service.scrapers.goibibo import GoibiboScraper
except ModuleNotFoundError:
    from scraper_service.scrapers.goibibo import GoibiboScraper

app = FastAPI(title="Scraper Service", version="1.0.0")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# -------------------------------------------------------------------
# Helpers
# -------------------------------------------------------------------

def _stub_if_test_mode(route_name: str, stub_data):
    """Return stub_data immediately if TEST_MODE is enabled."""
    if getattr(settings, "TEST_MODE", False):
        print(f"[STUB] {route_name} returning canned response")
        return stub_data
    return None


def merge_suggestions(*sources, rank_strategy: str = "score"):
    """
    Merge suggestion lists from multiple scrapers.
    Deduplicate by (city, country), merge scores and top_spots.
    """
    merged = {}
    for src in sources:
        for item in src:
            key = (item["city"], item.get("country", ""))
            if key not in merged:
                merged[key] = {
                    "city": item["city"],
                    "country": item.get("country", ""),
                    "score": item.get("score", 0.0),
                    "top_spots": list(item.get("top_spots", [])),
                }
            else:
                merged[key]["score"] += item.get("score", 0.0) * 0.5
                for spot in item.get("top_spots", []):
                    if spot not in merged[key]["top_spots"]:
                        merged[key]["top_spots"].append(spot)
                merged[key]["top_spots"] = merged[key]["top_spots"][:5]

    if rank_strategy == "spots":
        sorted_items = sorted(merged.values(), key=lambda x: len(x["top_spots"]), reverse=True)
    else:
        sorted_items = sorted(merged.values(), key=lambda x: x["score"], reverse=True)

    return [Suggestion(**item) for item in sorted_items]


# -------------------------------------------------------------------
# Startup
# -------------------------------------------------------------------

@app.on_event("startup")
def startup():
    mode = "TEST_MODE" if getattr(settings, "TEST_MODE", False) else "PROD_MODE"
    print(f"[scraper_service] starting on {settings.SCRAPER_HOST}:{settings.SCRAPER_PORT} [{mode}]")


# -------------------------------------------------------------------
# Routes
# -------------------------------------------------------------------

@app.get("/health", response_model=HealthResponse)
def health():
    return HealthResponse()


@app.post("/compare_prices", response_model=CompareResponse)
def compare_prices(req: CompareRequest):
    if stub := _stub_if_test_mode(
        "compare_prices",
        CompareResponse(success=True, results=[], failures=[], error=None),
    ):
        return stub

    try:
        with time_block("compare_prices endpoint"):
            return compare.compare_prices(req)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Scraper compare_prices error: {e}")


@app.post("/compare_flights", response_model=FlightCompareResponse)
def compare_flights_endpoint(req: FlightCompareRequest):
    if stub := _stub_if_test_mode(
        "compare_flights",
        FlightCompareResponse(success=True, results=[]),
    ):
        return stub

    try:
        with time_block("compare_flights endpoint"):
            return compare_flights.compare_flights(req)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Scraper compare_flights error: {e}")



@app.get("/suggest", response_model=SuggestResponse)
def suggest(query: str = Query(..., min_length=1)):
    # Debug logs for Phase 6 step 1
    log.info(f"[DEBUG] /suggest called with query={query}")
    log.info(f"[DEBUG] TEST_MODE={settings.TEST_MODE}, USE_LIVE_SCRAPERS={settings.USE_LIVE_SCRAPERS}")

    if stub := _stub_if_test_mode("suggest", SuggestResponse(items=[])):
        return stub

    results = []
    failures = []

    with time_block("suggest endpoint"):
        for scraper_cls in (AgodaScraper, GoibiboScraper):
            scraper_name = scraper_cls.__name__
            try:
                log.info(f"[DEBUG] Running {scraper_name} for query={query}")
                scraper = scraper_cls()
                items = scraper.suggest(query)
                results.append(items)
            except Exception as e:
                failures.append(f"{scraper_name} failed: {e}")
                log.warning(f"[DEBUG] {scraper_name} failed with error: {e}")

    merged = merge_suggestions(*results)
    return SuggestResponse(
        items=merged,
        failures=failures,
        meta={
            "source": "scrapers",
            "fetched_at": datetime.utcnow().isoformat() + "Z",
        },
    )


# -------------------------------------------------------------------
# Local dev entrypoint
# -------------------------------------------------------------------
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "scraper_service.app:app",
        host=settings.SCRAPER_HOST,
        port=settings.SCRAPER_PORT,
        reload=True,
    )
