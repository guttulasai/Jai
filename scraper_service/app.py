# scraper_service/app.py

import os
from typing import Dict, List, Tuple

from fastapi import FastAPI, Query
from common.schemas import (
    SuggestResponse,
    Suggestion,
    HealthResponse,
    CompareRequest,
    CompareResponse,
)
from .scrapers import SCRAPERS
from .compare import compare_prices as orchestrate_compare


def _load_dotenv(path: str = ".env"):
    if not os.path.exists(path):
        return
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())


_load_dotenv()

app = FastAPI(title="Scraper Service", version="1.0.0")


# ------------------------
# Health check
# ------------------------
@app.get("/health", response_model=HealthResponse)
def health():
    return HealthResponse()


# ------------------------
# Suggestion merge helper
# ------------------------
def merge_suggestions(*sources: List[Dict], rank_strategy: str = "score") -> List[Suggestion]:
    """
    Merge multiple suggestion lists from different scrapers.
    Deduplicates by (city, country), combines scores and top_spots.
    rank_strategy: "score" (default) or "spots" to sort by number of top_spots.
    """
    merged: Dict[Tuple[str, str], Dict] = {}
    for source in sources:
        for item in source:
            key = (item["city"], item["country"])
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



# ------------------------
# Suggest endpoint
# ------------------------
@app.get("/suggest", response_model=SuggestResponse)
def suggest(query: str = Query(..., min_length=1)):
    all_results = [s.suggest(query) for s in SCRAPERS]
    merged_items = merge_suggestions(*all_results)
    return SuggestResponse(items=merged_items)


# ------------------------
# Compare prices endpoint
# ------------------------
@app.post("/compare_prices", response_model=CompareResponse)
def compare_prices(req: CompareRequest):
    # Delegate to the orchestrator that handles signature differences and errors.
    return orchestrate_compare(req)


# ------------------------
# Local dev entrypoint
# ------------------------
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "scraper_service.app:app",
        host=os.getenv("HOST", "127.0.0.1"),
        port=int(os.getenv("PORT", "8012")),
        reload=True
    )
