"""Building conditions (point 24): every place has a real, checkable state, 0 to 100.

Weather and time wear it, fires and vandals damage it, villagers repair it with parts. A
broken place closes. Villagers read the true state in ``look_around`` and the "where" layer,
so a claim that the pier is falling apart can be checked.
"""

from __future__ import annotations

import json

from app import defaults
from app.foundation.common_service import seeded
from app.foundation.database_service.repositories import world_state

__all__ = ["START", "change", "closed", "describe", "get", "level", "on_hour", "set_value"]

START = 90  # the old fixed start; new places start between 85 and 100
_LEVELS = ((75, "in good condition"), (50, "worn"), (25, "damaged"), (0, "broken"))
_EXPOSED = {"port", "market", "farm", "park", "square"}


def _load() -> dict[str, int]:
    return json.loads(world_state.get("conditions") or "{}")


def _start(place: str) -> int:
    """A place's first condition: 85 to 100, different for each place and world, so they do
    not all wear out at once."""
    seed = world_state.get_int("seed", 0)
    low, high = defaults.CONDITION_START_RANGE
    return low + int(seeded.rng(seed, 0, "condition", place).random() * (high - low + 1))


def get(place: str) -> int:
    found = _load()
    if place not in found:
        return set_value(place, _start(place))  # fixed from now on, so it wears from here
    return found[place]


def set_value(place: str, value: int) -> int:
    found = _load()
    found[place] = max(0, min(100, int(value)))
    world_state.set_value("conditions", json.dumps(found))
    return found[place]


def change(place: str, delta: int) -> int:
    return set_value(place, get(place) + delta)


def level(value: int) -> str:
    return next(word for floor, word in _LEVELS if value >= floor)


def describe(place: str, name: str) -> str:
    value = get(place)
    return f"{name.capitalize()} is {level(value)} ({value}/100)."


def closed() -> set[str]:
    return {
        place for place, value in _load().items() if value <= 0 and not place.startswith("home_")
    }  # a broken house is still home


def on_hour(places: list[str], weather: str, midnight: bool) -> None:
    """Wear: one point a day everywhere; storms batter exposed places, rain a little."""
    hit = {"storm": 3, "rain": 0}.get(weather, 0)
    for place in places:
        loss = (1 if midnight else 0) + (hit if place in _EXPOSED else 0)
        if loss:
            change(place, -loss)
