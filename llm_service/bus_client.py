import os

import httpx

BUS_ACTOR = "rl1987~redbus-api-scraper"
APIFY_BASE = "https://api.apify.com/v2"


def _token() -> str:
    token = os.getenv("APIFY_TOKEN")
    if not token:
        raise RuntimeError("APIFY_TOKEN is not set")
    return token


async def search_buses(source: str, destination: str, date: str, max_items: int = 20) -> list[dict]:
    """Search buses between two cities via the Apify redBus scraper.

    Args:
        source: Source city name, e.g. "Hyderabad"
        destination: Destination city name, e.g. "Bangalore"
        date: Journey date in YYYY-MM-DD format
        max_items: Maximum number of bus results to return
    """
    payload = {
        "source": source,
        "destination": destination,
        "dateOfJourney": date,
        "country": "india",
        "pageSize": min(max_items, 20),
        "maxItems": max_items,
        "proxyConfiguration": {"useApifyProxy": True},
    }
    async with httpx.AsyncClient(timeout=180) as client:
        resp = await client.post(
            f"{APIFY_BASE}/acts/{BUS_ACTOR}/run-sync-get-dataset-items",
            json=payload,
            params={"token": _token()},
        )
        resp.raise_for_status()
        return resp.json()


def _rating(b) -> float:
    try:
        return float(b.get("rating") or 0)
    except (TypeError, ValueError):
        return 0.0


def _reviews(b) -> int:
    try:
        return int(str(b.get("numberOfReviews") or 0).replace(",", ""))
    except ValueError:
        return 0


def _fare(b) -> float:
    try:
        return float(b.get("minFare"))
    except (TypeError, ValueError):
        return float("inf")


def _label(b) -> str:
    dep = (b.get("departureTime") or "")[11:16]
    return f"{b.get('travelsName') or '?'} {b.get('busType') or ''}".strip() + (f", departs {dep}" if dep else "")


def format_bus_results(buses: list, budget: str = None) -> str:
    if not buses:
        return "No buses found for this route and date."

    total = len(buses)
    top = sorted(buses, key=lambda b: (-_rating(b), -_reviews(b), _fare(b)))[:5]
    lines = [f"Top {len(top)} of {total} buses (best rated first):\n"]
    for b in top:
        operator = b.get("travelsName") or b.get("operator") or "?"
        bus_type = b.get("busType") or "?"
        depart_raw = b.get("departureTime") or "?"
        arrive_raw = b.get("arrivalTime") or "?"
        depart = depart_raw[11:16] if len(depart_raw) >= 16 else depart_raw
        arrive = arrive_raw[11:16] if len(arrive_raw) >= 16 else arrive_raw
        duration_min = b.get("journeyDurationMin")
        seats = b.get("availableSeats", "?")
        min_fare = b.get("minFare") or "?"
        max_fare = b.get("maxFare") or ""
        rating = b.get("rating") or ""
        reviews = b.get("numberOfReviews") or ""
        boarding = b.get("boardingPoint") or ""
        dropping = b.get("droppingPoint") or ""

        dur_str = f"{duration_min // 60}h {duration_min % 60}m" if duration_min else "?"
        fare_str = f"₹{min_fare}" + (f"–₹{max_fare}" if max_fare and max_fare != min_fare else "")
        rating_str = (f" | ⭐ {rating}" + (f" ({reviews} reviews)" if reviews else "")) if rating else ""
        tags = [label for flag, label in (
            (b.get("isAc"), "AC"),
            (b.get("isSleeper"), "Sleeper"),
            (b.get("isLiveTrackingAvailable"), "Live Tracking"),
        ) if flag]
        tags_str = f" [{', '.join(tags)}]" if tags else ""
        route_str = f"\n   Boarding: {boarding} → Dropping: {dropping}" if boarding and dropping else ""

        lines.append(
            f"🚌 {operator}{tags_str} — {bus_type}\n"
            f"   Departs: {depart} → Arrives: {arrive} | Duration: {dur_str}\n"
            f"   Fare: {fare_str} | Seats available: {seats}{rating_str}"
            f"{route_str}\n"
        )
    # Picks are computed over all results, not just the top 5 shown above.
    lines.append("Recommended:")
    best = max(buses, key=lambda b: (_rating(b), _reviews(b)))
    lines.append(f"  Best rated: {_label(best)} (⭐ {_rating(best)}, {_reviews(best)} reviews, from ₹{_fare(best):g})")
    cheapest = min(buses, key=_fare)
    lines.append(f"  Cheapest: {_label(cheapest)} (from ₹{_fare(cheapest):g}, ⭐ {_rating(cheapest)})")
    with_dur = [b for b in buses if b.get("journeyDurationMin")]
    if with_dur:
        fastest = min(with_dur, key=lambda b: b["journeyDurationMin"])
        d = fastest["journeyDurationMin"]
        lines.append(f"  Fastest: {_label(fastest)} ({d // 60}h {d % 60}m, from ₹{_fare(fastest):g})")
    lines.append("\nFares and seats are live from redBus and can change. Book on redBus.")
    return "\n".join(lines)
