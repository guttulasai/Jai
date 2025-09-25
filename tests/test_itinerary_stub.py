# modular/tests/test_itinerary_stub.py

import asyncio
import sys
from datetime import date
import httpx

# Adjust if your gateway runs on a different port
GATEWAY_URL = "http://localhost:8010"

async def main():
    live_mode = "--live" in sys.argv
    if live_mode:
        print("🔵 Running in LIVE mode — ensure TEST_MODE=0 and USE_LIVE_SCRAPERS=1 in your env.")
    else:
        print("🟢 Running in STUB mode — using gateway's built-in fake itinerary.")

    payload = {
        "origin": "Delhi",
        "destination": "Goa",
        "start_date": str(date.today()),
        "duration_days": 3,
        "guests": 2
    }

    async with httpx.AsyncClient() as client:
        r = await client.post(f"{GATEWAY_URL}/itinerary", json=payload)
        r.raise_for_status()
        data = r.json()

    print("\n=== /itinerary response ===")
    fetched_at = data.get("fetched_at")
    print(f"Fetched at: {fetched_at or 'N/A'}")

    # Flights
    print("\nFlights:")
    flights = data.get("flights", [])
    if flights:
        for f in flights:
            airline = f.get("airline", "Unknown Airline")
            price = f.get("price", "N/A")
            source = f.get("source", "N/A")
            link = f.get("link") or "N/A"
            print(f"  - {airline} | {price} | {source} | {link}")
    else:
        print("  (no flights returned)")

    # Hotels
    print("\nHotels:")
    hotels = data.get("hotels", [])
    if hotels:
        for h in hotels:
            name = h.get("name") or h.get("service") or "Unknown Hotel"
            price = h.get("price", "N/A")
            currency = h.get("currency") or ""
            link = h.get("link") or "N/A"
            print(f"  - {name} | {price} {currency} | {link}")
    else:
        print("  (no hotels returned)")

    # Plan
    print("\nPlan:")
    plan = data.get("plan", [])
    if plan:
        for day in plan:
            day_num = day.get("day", "?")
            activities = day.get("activities", [])
            print(f"  Day {day_num}:")
            if activities:
                for act in activities:
                    print(f"    • {act}")
            else:
                print("    (no activities listed)")
    else:
        print("  (no plan returned)")

if __name__ == "__main__":
    asyncio.run(main())
