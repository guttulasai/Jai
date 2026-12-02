"""
IGNAV flight API client for Jai.
Base URL: https://ignav.com/api   Auth: X-Api-Key header (IGNAV_API_KEY env var)
"""
import asyncio
import os
from datetime import datetime
from typing import Optional

import httpx

IGNAV_BASE = "https://ignav.com/api"

# City -> airport codes. Cities with two airports list both; both get searched.
CITY_TO_IATA = {
    "visakhapatnam": ["VTZ"], "vizag": ["VTZ"], "vishakhapatnam": ["VTZ"],
    "goa": ["GOI", "GOX"], "panaji": ["GOI", "GOX"],
    "mumbai": ["BOM"], "bombay": ["BOM"],
    "delhi": ["DEL"], "new delhi": ["DEL"],
    "bangalore": ["BLR"], "bengaluru": ["BLR"],
    "hyderabad": ["HYD"], "secunderabad": ["HYD"],
    "chennai": ["MAA"], "madras": ["MAA"],
    "kolkata": ["CCU"], "calcutta": ["CCU"],
    "pune": ["PNQ"], "ahmedabad": ["AMD"], "jaipur": ["JAI"],
    "kochi": ["COK"], "cochin": ["COK"],
    "thiruvananthapuram": ["TRV"], "trivandrum": ["TRV"],
    "lucknow": ["LKO"], "varanasi": ["VNS"], "amritsar": ["ATQ"],
    "guwahati": ["GAU"], "bhubaneswar": ["BBI"], "patna": ["PAT"],
    "indore": ["IDR"], "nagpur": ["NAG"], "coimbatore": ["CJB"],
    "madurai": ["IXM"], "mangalore": ["IXE"], "mangaluru": ["IXE"],
    "srinagar": ["SXR"], "udaipur": ["UDR"], "chandigarh": ["IXC"],
    "dehradun": ["DED"], "port blair": ["IXZ"], "bagdogra": ["IXB"],
    "siliguri": ["IXB"], "ranchi": ["IXR"], "raipur": ["RPR"],
    "bhopal": ["BHO"], "surat": ["STV"], "vadodara": ["BDQ"],
    "tirupati": ["TIR"], "vijayawada": ["VGA"], "rajahmundry": ["RJA"],
    "leh": ["IXL"],
}


def _headers() -> dict:
    key = os.getenv("IGNAV_API_KEY")
    if not key:
        raise RuntimeError("IGNAV_API_KEY is not set")
    return {"X-Api-Key": key, "Content-Type": "application/json"}


async def search_airports(query: str) -> list[dict]:
    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.get(f"{IGNAV_BASE}/airports", params={"q": query}, headers=_headers())
        resp.raise_for_status()
        return resp.json()


async def resolve_airports(place: str) -> list[str]:
    """City name or IATA code -> list of Indian airport codes."""
    p = place.strip()
    if len(p) == 3 and p.isalpha() and p.lower() not in CITY_TO_IATA:
        return [p.upper()]
    if p.lower() in CITY_TO_IATA:
        return CITY_TO_IATA[p.lower()]
    results = await search_airports(p)
    codes = [a.get("iata") or a.get("code") for a in results
             if (a.get("country") or "").upper() in ("IN", "INDIA")]
    return [c for c in codes if c][:2]


async def search_one_way(origin: str, destination: str, date: str, adults: int = 1,
                         cabin_class: str = "economy") -> list[dict]:
    payload = {
        "origin": origin,
        "destination": destination,
        "departure_date": date,
        "adults": adults,
        "cabin_class": cabin_class,
        "market": "IN",
    }
    async with httpx.AsyncClient(timeout=20) as client:
        resp = await client.post(f"{IGNAV_BASE}/fares/one-way", json=payload, headers=_headers())
        resp.raise_for_status()
        return resp.json().get("itineraries", [])


async def search_many(origins: list[str], destinations: list[str], date: str, adults: int = 1) -> list[dict]:
    """Search every origin/destination airport pair and merge the results."""
    pairs = [(o, d) for o in origins for d in destinations if o != d]
    results = await asyncio.gather(*(search_one_way(o, d, date, adults) for o, d in pairs),
                                   return_exceptions=True)
    merged, errors = [], []
    for r in results:
        if isinstance(r, Exception):
            errors.append(r)
        else:
            merged.extend(r)
    if not merged and errors:
        raise errors[0]
    seen, unique = set(), []
    for it in merged:
        if it.get("ignav_id") not in seen:
            seen.add(it.get("ignav_id"))
            unique.append(it)
    return unique


async def get_booking_links(ignav_id: str) -> list[dict]:
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.post(f"{IGNAV_BASE}/fares/booking-links",
                                 json={"ignav_id": ignav_id}, headers=_headers())
        resp.raise_for_status()
        return resp.json().get("booking_options", [])


def first_booking_link(options: list[dict]) -> Optional[str]:
    """Best single booking link from a booking-links response: '<provider> ₹<price> → <url>'."""
    for group in options or []:
        for link in group.get("links", []):
            url = link.get("url")
            if not url:
                continue
            provider = link.get("provider_name") or link.get("provider") or "Book"
            price = (link.get("price") or {}).get("amount") or (link.get("price") or {}).get("total")
            try:
                price_str = f" ₹{int(float(price)):,}" if price else ""
            except (TypeError, ValueError):
                price_str = ""
            return f"{provider}{price_str} → {url}"
    return None


# ── Formatting ────────────────────────────────────────────────────────────────

def _price(it) -> float:
    p = it.get("price") or {}
    try:
        return float(p.get("amount", p.get("total")))
    except (TypeError, ValueError):
        return float("inf")


def _duration(it) -> int:
    return (it.get("outbound") or {}).get("duration_minutes") or 10**9


def _hm(ts: str) -> str:
    return ts[11:16] if ts and len(ts) >= 16 else (ts or "?")


def describe(it: dict) -> dict:
    out = it.get("outbound") or {}
    segs = out.get("segments") or []
    first, last = (segs[0], segs[-1]) if segs else ({}, {})
    carriers = []
    for s in segs:
        name = s.get("operating_carrier_name") or out.get("carrier") or s.get("marketing_carrier_code") or "?"
        if name not in carriers:
            carriers.append(name)
    flights = ", ".join(f"{s.get('marketing_carrier_code') or ''}{s.get('flight_number') or ''}" for s in segs)
    route = " → ".join([first.get("departure_airport", "?")] + [s.get("arrival_airport", "?") for s in segs])

    dep, arr = first.get("departure_time_local", ""), last.get("arrival_time_local", "")
    plus = ""
    try:
        days = (datetime.fromisoformat(arr[:10]) - datetime.fromisoformat(dep[:10])).days
        plus = f" (+{days})" if days > 0 else ""
    except ValueError:
        pass

    dur = out.get("duration_minutes")
    stops = max(len(segs) - 1, 0)
    return {
        "airline": " + ".join(carriers),
        "flights": flights,
        "route": route,
        "dep": _hm(dep),
        "arr": _hm(arr) + plus,
        "duration": f"{dur // 60}h {dur % 60}m" if dur else "?",
        "stops": "Nonstop" if stops == 0 else f"{stops} stop" + ("s" if stops > 1 else ""),
        "price": _price(it),
    }


def format_flight_results(itineraries: list[dict], budget: Optional[int] = None,
                          links: Optional[dict] = None, heading: str = "") -> str:
    if not itineraries:
        return f"{heading}No flights found for this route and date."

    links = links or {}
    total = len(itineraries)
    shown = sorted(itineraries, key=lambda it: (_price(it), _duration(it)))[:5]
    lines = [f"{heading}Top {len(shown)} of {total} flights (cheapest first):\n"]
    for it in shown:
        d = describe(it)
        tag = ""
        if budget:
            tag = " ✅ within budget" if d["price"] <= budget else " ⚠️ over budget"
        lines.append(
            f"✈️ {d['airline']} ({d['flights']}) | {d['route']}\n"
            f"   {d['dep']} → {d['arr']} | {d['stops']} | {d['duration']} | ₹{d['price']:,.0f}{tag}\n"
        )

    cheapest = min(itineraries, key=lambda it: (_price(it), _duration(it)))
    fastest = min(itineraries, key=lambda it: (_duration(it), _price(it)))

    def pick(label, it):
        d = describe(it)
        line = f"  {label}: {d['airline']} {d['dep']} → {d['arr']}, {d['stops']}, {d['duration']}, ₹{d['price']:,.0f}"
        link = links.get(it.get("ignav_id"))
        return line + (f"\n     Book: {link}" if link else "")

    lines.append("Recommended:")
    lines.append(pick("Cheapest", cheapest))
    if fastest is not cheapest:
        lines.append(pick("Fastest", fastest))
    if budget:
        within = [it for it in itineraries if _price(it) <= budget]
        if not within:
            lines.append(f"  Nothing is within your ₹{budget:,} budget. The cheapest is "
                         f"₹{_price(cheapest) - budget:,.0f} over.")
    lines.append("\nPrices are live from IGNAV and can change at booking.")
    return "\n".join(lines)


def picks_for_links(itineraries: list[dict]) -> list[dict]:
    """The itineraries we fetch booking links for: cheapest and fastest."""
    if not itineraries:
        return []
    cheapest = min(itineraries, key=lambda it: (_price(it), _duration(it)))
    fastest = min(itineraries, key=lambda it: (_duration(it), _price(it)))
    return [cheapest] if fastest is cheapest else [cheapest, fastest]
