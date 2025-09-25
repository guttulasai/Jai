# modular/common/utils/run_logger.py

import json
import os
from datetime import datetime
from pathlib import Path

LOG_PATH = Path(os.getenv("SCRAPER_RUN_LOG", "logs/live_runs.jsonl"))

def log_run(provider: str, endpoint: str, request: dict, response: dict, latency_ms: int, errors=None):
    """
    Append a structured JSON log entry for a scraper run.
    """
    entry = {
        "provider": provider,
        "mode": "live" if os.getenv("USE_LIVE_SCRAPERS") == "1" else "stub",
        "endpoint": endpoint,
        "request": request,
        "response_meta": {
            "fetched_at": datetime.utcnow().isoformat() + "Z",
            "result_count": len(response.get("results", [])) if isinstance(response, dict) else None,
            "success": response.get("success", True) if isinstance(response, dict) else True,
        },
        "perf": {
            "latency_ms": latency_ms,
            "errors": errors or []
        },
        "sample_result": None
    }

    # Capture one representative result if available
    if isinstance(response, dict) and response.get("results"):
        entry["sample_result"] = response["results"][0]

    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")

    return entry
