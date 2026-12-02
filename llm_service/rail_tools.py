import asyncio
import logging
from typing import Any, Type

from crewai.tools import BaseTool
from pydantic import BaseModel, field_validator

from rail_client import city_to_station_code, format_train_results, search_trains

log = logging.getLogger(__name__)


class TrainSearchInput(BaseModel):
    from_city: str
    to_city: str
    date: str

    @field_validator("from_city", "to_city", "date", mode="before")
    @classmethod
    def coerce_to_str(cls, v):
        if isinstance(v, dict):
            return str(list(v.values())[0])
        return str(v)


class SearchTrainsTool(BaseTool):
    name: str = "Search Trains"
    description: str = (
        "Search for trains between two Indian cities on a given date. "
        "Pass from_city (origin city name or station code), "
        "to_city (destination city name or station code), "
        "and date in YYYY-MM-DD format. "
        "Returns trains running that day with per-class availability and recommendations."
    )
    args_schema: Type[BaseModel] = TrainSearchInput
    result_as_answer: bool = True

    def _run(self, from_city: Any, to_city: Any, date: Any) -> str:
        from_code = city_to_station_code(str(from_city))
        to_code = city_to_station_code(str(to_city))
        date_str = str(date).strip()
        try:
            trains = asyncio.run(search_trains(from_code, to_code, date_str))
        except Exception:
            log.exception("Train search failed for %s -> %s on %s", from_code, to_code, date_str)
            return (
                f"Sorry, train search is unavailable right now for {from_city} to {to_city} "
                f"on {date_str}. Please try again in a few minutes, or check IRCTC directly."
            )
        return format_train_results(trains, date=date_str)
