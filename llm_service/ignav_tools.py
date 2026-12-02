"""
CrewAI tool for flight search, backed by IGNAV.
Airport lookup, search, picks and booking links all happen in code;
the tool output is the final answer.
"""
import asyncio
import logging
from datetime import date as date_cls
from typing import Any, Optional, Type

from crewai.tools import BaseTool
from pydantic import BaseModel, field_validator

from ignav_client import (
    first_booking_link, format_flight_results, get_booking_links,
    picks_for_links, resolve_airports, search_many,
)

log = logging.getLogger(__name__)


def _plain(v):
    if isinstance(v, dict):
        v = next(iter(v.values()), "")
    return v


class FlightSearchInput(BaseModel):
    from_city: str
    to_city: str
    date: str
    budget_inr: int = 0
    adults: int = 1
    return_date: Optional[str] = None

    @field_validator("from_city", "to_city", "date", mode="before")
    @classmethod
    def to_str(cls, v):
        return str(_plain(v)).strip()

    @field_validator("return_date", mode="before")
    @classmethod
    def to_opt_str(cls, v):
        v = _plain(v)
        v = str(v).strip() if v is not None else ""
        return v if v and v.lower() not in ("none", "null", "n/a", "") else None

    @field_validator("budget_inr", "adults", mode="before")
    @classmethod
    def to_int(cls, v):
        v = _plain(v)
        digits = "".join(ch for ch in str(v) if ch.isdigit())
        return int(digits) if digits else 0


async def _leg(src: str, dst: str, when: str, adults: int, budget: int, heading: str) -> str:
    origins, dests = await resolve_airports(src), await resolve_airports(dst)
    if not origins:
        return f"{heading}Couldn't find an airport for '{src}'."
    if not dests:
        return f"{heading}Couldn't find an airport for '{dst}'."
    its = await search_many(origins, dests, when, adults or 1)
    links = {}
    for it in picks_for_links(its):
        try:
            link = first_booking_link(await get_booking_links(it["ignav_id"]))
            if link:
                links[it["ignav_id"]] = link
        except Exception:
            log.exception("Booking link lookup failed for %s", it.get("ignav_id"))
    return format_flight_results(its, budget=budget or None, links=links, heading=heading)


def _check_date(d: str) -> Optional[str]:
    try:
        when = date_cls.fromisoformat(d)
    except ValueError:
        return f"'{d}' isn't a valid date (expected YYYY-MM-DD)."
    if when < date_cls.today():
        return f"{d} is in the past."
    return None


class SearchFlightsTool(BaseTool):
    name: str = "Search Flights"
    description: str = (
        "Search flights between two Indian cities. Pass from_city and to_city as city names "
        "(e.g. 'Visakhapatnam', 'Goa'), date as YYYY-MM-DD, budget_inr (0 if none), adults, "
        "and return_date as YYYY-MM-DD only for round trips. Returns flights with "
        "recommendations and booking links."
    )
    args_schema: Type[BaseModel] = FlightSearchInput
    result_as_answer: bool = True

    def _run(self, from_city: Any, to_city: Any, date: Any, budget_inr: int = 0,
             adults: int = 1, return_date: Optional[str] = None) -> str:
        args = FlightSearchInput(from_city=from_city, to_city=to_city, date=date,
                                 budget_inr=budget_inr, adults=adults, return_date=return_date)
        from_city, to_city, date = args.from_city, args.to_city, args.date
        budget_inr, adults, return_date = args.budget_inr, args.adults, args.return_date
        for d in filter(None, [date, return_date]):
            problem = _check_date(d)
            if problem:
                return f"Sorry, I can't search that: {problem}"

        async def run():
            parts = [await _leg(from_city, to_city, date, adults, budget_inr,
                                f"Outbound {from_city} → {to_city} on {date}\n")]
            if return_date:
                parts.append(await _leg(to_city, from_city, return_date, adults, budget_inr,
                                        f"Return {to_city} → {from_city} on {return_date}\n"))
            return "\n\n".join(parts)

        try:
            return asyncio.run(run())
        except Exception:
            log.exception("Flight search failed for %s -> %s on %s", from_city, to_city, date)
            return (f"Sorry, flight search is unavailable right now for {from_city} to {to_city} "
                    f"on {date}. Please try again in a few minutes.")
