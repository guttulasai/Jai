# scraper_service/app.py

from typing import Dict, List, Tuple

from fastapi import FastAPI, Query, Depends
from modular.llm_service.dependencies import require_api_key

from common.schemas import (
    SuggestResponse,
    Suggestion,
    HealthResponse,
    CompareRequest,
    CompareResponse,
)
from .scrapers import SCRAPERS
from .compare import compare_prices as orchestrate_compare
from modular.common.utils.perf import time_block
from .config import settings  # <-- wire config

app = FastAPI(title="Scraper Service", version="1.0.0")

@app.on_event("startup")
def startup():
    mode = "TEST_MODE" if getattr(settings, "TEST_MODE", False) else "PROD_MODE"
    print(f"[scraper_service] starting on {settings.HOST}:{settings.PORT} [{mode}]")

@app.get("/health", response_model=HealthResponse)
def health():
    return HealthResponse()

def merge_suggestions(*sources: List[Dict], rank_strategy: str = "score") -> List[Suggestion]:
    merged: Dict[Tuple[str, str], Dict] = {}
    for source in sources:
        for item in source:
            key = (item.get("city"), item.get("country"))
            if key not in merged:
                merged[key] = item
            else:
                merged[key]["score"] = round(
                    min(2.0, merged[key]["score"] + item["score"] * 0.5), 3
                )
                merged[key]["top_spots"] = list(
                    dict.fromkeys(merged[key]["top_spots"] + item["top_spots"])
                )[:5]

    items = [
        Suggestion(
            city=k[0],
            country=k[1],
            score=v["score"],
            top_spots=v["top_spots"]
        )
        for k, v in merged.items()
    ]
    if rank_strategy == "spots":
        items.sort(key=lambda x: len(x.top_spots), reverse=True)
    else:
        items.sort(key=lambda x: x.score, reverse=True)
    return items

@app.get("/suggest", response_model=SuggestResponse)
def suggest(query: str = Query(..., min_length=1)):
    with time_block("/suggest total"):
        all_results = [s.suggest(query) for s in SCRAPERS]
        merged_items = merge_suggestions(*all_results)
        return SuggestResponse(items=merged_items)

# Conditional API key dependency (tests don't pass headers)
_deps_compare = [] if getattr(settings, "TEST_MODE", False) else [Depends(require_api_key)]

@app.post("/compare_prices", response_model=CompareResponse, dependencies=_deps_compare)
def compare_prices(req: CompareRequest):
    with time_block("/compare_prices total"):
        return orchestrate_compare(req)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "scraper_service.app:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=True
    )
