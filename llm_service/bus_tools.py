"""
Bus tools for CrewAI, backed by the Apify redBus scraper.
"""
import asyncio
import logging
from typing import Any, Type

from crewai.tools import BaseTool
from pydantic import BaseModel, field_validator

from bus_client import format_bus_results, search_buses

log = logging.getLogger(__name__)


class BusSearchInput(BaseModel):
    from_city: str
    to_city: str
    date: str  # YYYY-MM-DD

    @field_validator("from_city", "to_city", "date", mode="before")
    @classmethod
    def coerce_to_str(cls, v):
        if isinstance(v, dict):
            return str(list(v.values())[0])
        return str(v)


class SearchBusesTool(BaseTool):
    name: str = "Search Buses"
    description: str = (
        "Search for buses between two Indian cities on a given date using redBus. "
        "Pass from_city (origin city name, e.g. 'Hyderabad'), "
        "to_city (destination city name, e.g. 'Bangalore'), "
        "and date in YYYY-MM-DD format. "
        "Returns bus operators, types, departure/arrival times, fares, and seat availability."
    )
    args_schema: Type[BaseModel] = BusSearchInput
    result_as_answer: bool = True

    def _run(self, from_city: Any, to_city: Any, date: Any) -> str:
        source = str(from_city).strip()
        destination = str(to_city).strip()
        date_str = str(date).strip()
        try:
            buses = asyncio.run(search_buses(source, destination, date_str))
        except Exception:
            log.exception("Bus search failed for %s -> %s on %s", source, destination, date_str)
            return (
                f"Sorry, bus search is unavailable right now for {source} to {destination} "
                f"on {date_str}. Please try again in a few minutes."
            )
        return format_bus_results(buses)
