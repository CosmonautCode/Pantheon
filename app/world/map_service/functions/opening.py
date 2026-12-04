"""Whether a place is open: its hours, the weather, and closures made by law."""

from __future__ import annotations

from app.foundation.common_service import village_time
from app.world.map_service.functions import places

__all__ = ["closed_reason", "is_open"]

_RAIN_CLOSES = {"market": "The Market stalls are shut in bad weather."}


def closed_reason(
    key: str, round_no: int, weather: str, closed_by_law: frozenset[str] = frozenset()
) -> str | None:
    """Why ``key`` is closed now, or ``None`` when it is open."""
    place = places.PLACES[key]
    if key in closed_by_law:
        return f"{place.name.capitalize()} is closed by village law."
    if weather in ("rain", "storm") and key in _RAIN_CLOSES:
        return _RAIN_CLOSES[key]
    if place.hours is None:
        return None
    start, end = place.hours
    hour = village_time.hour_of(round_no)
    if start <= hour < end:
        return None
    end_text = "midnight" if end == 24 else f"{end:02d}:00"
    return f"{place.name.capitalize()} is open from {start:02d}:00 to {end_text}."


def is_open(key: str, round_no: int, weather: str) -> bool:
    return closed_reason(key, round_no, weather) is None
