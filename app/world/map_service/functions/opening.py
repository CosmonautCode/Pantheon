"""Whether a place is open: its hours, the weather, and closures made by law."""

from __future__ import annotations

import json

from app.foundation.common_service import village_time
from app.foundation.database_service.errors import DatabaseNotConfigured
from app.foundation.database_service.repositories import world_state
from app.world.map_service.functions import places

__all__ = ["closed_reason", "hours_of", "is_open", "reset_hours", "set_hours"]

_STORM_CLOSES = {"market": "The Market stalls are shut in the storm."}  # rain leaves them open


def closed_reason(
    key: str, round_no: int, weather: str, closed_by_law: frozenset[str] = frozenset()
) -> str | None:
    """Why ``key`` is closed now, or ``None`` when it is open."""
    place = places.PLACES[key]
    if key in closed_by_law:
        return f"{place.name.capitalize()} is closed by village law."
    if weather == "storm" and key in _STORM_CLOSES:
        return _STORM_CLOSES[key]
    hours = hours_of(key)
    if hours is None:
        return None
    start, end = hours
    hour = village_time.hour_of(round_no)
    if start <= hour < end:
        return None
    end_text = "midnight" if end == 24 else f"{end:02d}:00"
    return f"{place.name.capitalize()} is open from {start:02d}:00 to {end_text}."


def is_open(key: str, round_no: int, weather: str) -> bool:
    return closed_reason(key, round_no, weather) is None


def _overrides() -> dict:
    try:
        return json.loads(world_state.get("opening_hours") or "{}")
    except DatabaseNotConfigured:
        return {}


def hours_of(key: str) -> tuple[int, int] | None:
    """Opening hours: the Overseer's, else the place's own. ``None`` means always open."""
    found = _overrides().get(key, "default")
    if found == "default":
        return places.PLACES[key].hours
    return None if found == "always" else (int(found[0]), int(found[1]))


def set_hours(key: str, hours: tuple[int, int] | None) -> None:
    found = _overrides()
    found[key] = "always" if hours is None else [max(0, hours[0]), min(24, hours[1])]
    world_state.set_value("opening_hours", json.dumps(found))


def reset_hours(key: str) -> None:
    """Back to the place's own hours."""
    found = _overrides()
    found.pop(key, None)
    world_state.set_value("opening_hours", json.dumps(found))
