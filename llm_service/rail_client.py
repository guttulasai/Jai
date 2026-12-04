import os
from datetime import datetime

import httpx

RAIL_ACTOR = "jungle_synthesizer~indian-railways-timetable-scraper"
APIFY_BASE = "https://api.apify.com/v2"

CITY_TO_CODE = {
    "mumbai": "CSTM", "bombay": "CSTM",
    "delhi": "NDLS", "new delhi": "NDLS",
    "bangalore": "SBC", "bengaluru": "SBC",
    "chennai": "MAS", "madras": "MAS",
    "kolkata": "HWH", "calcutta": "HWH",
    "pune": "PUNE", "ahmedabad": "ADI", "surat": "ST", "jaipur": "JP",
    "lucknow": "LKO", "nagpur": "NGP", "indore": "INDB", "bhopal": "BPL",
    "visakhapatnam": "VSKP", "vizag": "VSKP",
    "coimbatore": "CBE", "kochi": "ERS", "cochin": "ERS",
    "thiruvananthapuram": "TVC", "trivandrum": "TVC",
    "patna": "PNBE", "bhubaneswar": "BBS", "guwahati": "GHY",
    "varanasi": "BSB", "agra": "AGC",
    "hyderabad": "HYB", "secunderabad": "SC",
}


def city_to_station_code(city: str) -> str:
    return CITY_TO_CODE.get(city.strip().lower(), city.strip().upper())


def _token() -> str:
    token = os.getenv("APIFY_TOKEN")
    if not token:
        raise RuntimeError("APIFY_TOKEN is not set")
    return token


async def search_trains(from_code: str, to_code: str, date: str) -> list:
    """Trains between two stations, with real availability for the journey date."""
    payload = {
        "mode": "train_search",
        "originStation": from_code.upper(),
        "destinationStation": to_code.upper(),
        "date": date,
        "includeAvailability": True,
        "maxItems": 20,
    }
    async with httpx.AsyncClient(timeout=180) as client:
        resp = await client.post(
            f"{APIFY_BASE}/acts/{RAIL_ACTOR}/run-sync-get-dataset-items",
            json=payload,
            params={"token": _token()},
        )
        resp.raise_for_status()
        return resp.json()


def _chance(entry: dict) -> int:
    """Rough chance of a confirmed seat for one class entry (0-100)."""
    status = (entry.get("status") or "").upper()
    if status.startswith("AVAIL") or status.startswith("AVL") or status.startswith("CURR_AVBL"):
        return 100
    if "REGRET" in status or "NOT AVAIL" in status:
        return 0
    try:
        return int(entry.get("confirm_chance_pct") or 0)
    except (TypeError, ValueError):
        return 0


def _bookable(t: dict) -> list:
    return [a for a in (t.get("availability") or []) if _chance(a) > 0]


def _label(t: dict) -> str:
    return f"{t.get('train_number')} {t.get('train_name')}"


def format_train_results(trains: list, date: str = None, budget_class: str = None) -> str:
    if not trains:
        return "No trains found for this route."

    total = len(trains)
    day = None
    if date:
        try:
            day = datetime.strptime(date, "%Y-%m-%d").strftime("%a")
        except ValueError:
            day = None

    if day:
        trains = [t for t in trains if not t.get("runs_on") or day in t["runs_on"]]
        if not trains:
            return f"No trains run on {day} {date} on this route ({total} run on other days)."

    # Same stations and same times usually means one service listed under two numbers.
    # Keep the record that has availability and note the other number.
    merged = {}
    for t in trains:
        key = (t.get("from_code"), t.get("to_code"), t.get("departure_time"), t.get("arrival_time"))
        if key not in merged:
            merged[key] = dict(t, also_listed_as=[])
            continue
        kept = merged[key]
        if not kept.get("availability") and t.get("availability"):
            merged[key] = dict(t, also_listed_as=kept["also_listed_as"] + [kept.get("train_number")])
        else:
            kept["also_listed_as"].append(t.get("train_number"))
    trains = list(merged.values())

    running = len(trains)
    trains = sorted(trains, key=lambda t: t.get("duration_minutes") or 10**9)[:4]
    when = f" on {day} {date}" if day else ""
    lines = [f"Top {len(trains)} of {running} trains running{when} (fastest first):\n"]

    for t in trains:
        duration = t.get("duration_minutes")
        dur_str = f"{duration // 60}h {duration % 60}m" if duration else "?"
        avail = t.get("availability") or []
        if avail:
            seats = " | ".join(
                f"{a.get('travel_class')} Rs.{a.get('fare_inr')} {a.get('status_display') or a.get('status')}"
                + (f" ({a.get('confirm_chance_pct')}% confirm)" if a.get("confirm_chance_pct") not in (None, 0, 100) else "")
                for a in avail[:4]
            )
        else:
            seats = "availability not published for this date"
        also = t.get("also_listed_as") or []
        lines.append(
            f"Train {_label(t)}" + (f" (also listed as {', '.join(also)})" if also else "") + "\n"
            f"   {t.get('from_station', '?')} {t.get('departure_time', '?')} -> "
            f"{t.get('to_station', '?')} {t.get('arrival_time', '?')} | {dur_str}\n"
            f"   {seats}\n"
        )

    lines.append("Recommended:")
    d0 = trains[0].get("duration_minutes")
    lines.append(f"  Fastest: {_label(trains[0])}" + (f" ({d0 // 60}h {d0 % 60}m)" if d0 else "")
                 + ("" if trains[0].get("availability") else ", availability not published, check IRCTC"))

    bookable = [(t, a) for t in trains for a in _bookable(t)]
    if bookable:
        t, a = max(bookable, key=lambda x: (_chance(x[1]), -(x[1].get("fare_inr") or 10**9)))
        lines.append(f"  Best chance of a seat: {_label(t)} {a.get('travel_class')} "
                     f"({a.get('status_display') or a.get('status')}, ~{_chance(a)}%)")
        t, a = min(bookable, key=lambda x: x[1].get("fare_inr") or 10**9)
        lines.append(f"  Cheapest bookable: {_label(t)} {a.get('travel_class')} Rs.{a.get('fare_inr')} "
                     f"({a.get('status_display') or a.get('status')})")
    else:
        lines.append("  No class shows a realistic chance of a confirmed seat on this date. Consider Tatkal or another date.")

    checked = [a.get("source_checked_at") for t in trains for a in (t.get("availability") or []) if a.get("source_checked_at")]
    if checked:
        lines.append(f"\nAvailability checked at {max(checked)[:16].replace('T', ' ')}. Book on IRCTC.")
    return "\n".join(lines)
