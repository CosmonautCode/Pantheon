"""Building conditions (point 24): every place has a real, checkable state, 0 to 100.

Weather and time wear it, fires and vandals damage it, villagers repair it with parts. Villagers
read the true state in ``look_around`` and the "where" layer, so a claim that the pier is
falling apart can be checked.

Doc 35: six states. Weather and age never take a place below ``WEAR_FLOOR`` (10); only fire,
vandals, soldiers, heavy overgrowth and the Overseer can take it lower. Below 10 a place is
closed. At 0 it is destroyed: repair cannot bring it back, only a rebuild.
"""

from __future__ import annotations

import json

from app import defaults
from app.foundation.common_service import seeded
from app.foundation.database_service.repositories import world_state

__all__ = [
    "CLOSED_BELOW", "START", "change", "closed", "describe", "destroyed", "get", "level",
    "on_hour", "set_value", "state", "states",
]  # fmt: skip

START = 90  # the old fixed start; new places start between 85 and 100
CLOSED_BELOW = 10  # a place below this is shut (unsafe to enter)
_LEVELS = ((75, "fine"), (50, "worn"), (25, "damaged"), (10, "unsafe"), (1, "ruinous"),
           (0, "destroyed"))  # fmt: skip
_WORDS = {"fine": "in good condition", "worn": "worn", "damaged": "damaged",
          "unsafe": "damaged and unsafe", "ruinous": "a ruin, closed",
          "destroyed": "destroyed: it must be rebuilt"}  # fmt: skip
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


def change(place: str, delta: int, floor: int = 0) -> int:
    """Add ``delta``. A loss stops at ``floor`` (wear uses the wear floor) but never raises a
    place that is already below it."""
    now = get(place)
    if delta < 0:
        return set_value(place, max(min(now, floor), now + delta))
    return set_value(place, now + delta)


def state(value: int) -> str:
    """One of fine, worn, damaged, unsafe, ruinous, destroyed."""
    return next(word for low, word in _LEVELS if value >= low)


def level(value: int) -> str:
    """The state in words, for villagers."""
    return _WORDS[state(value)]


def states() -> tuple[str, ...]:
    return tuple(word for _, word in _LEVELS)


def destroyed(place: str) -> bool:
    return get(place) <= 0


def describe(place: str, name: str) -> str:
    value = get(place)
    return f"{name.capitalize()} is {level(value)} ({value}/100)."


def closed() -> set[str]:
    """Places too broken to enter. A broken house is still home (who loses a destroyed house
    is the fire's business, doc 35 G3)."""
    return {
        place for place, value in _load().items()
        if value < CLOSED_BELOW and not place.startswith("home_")
    }  # fmt: skip


def on_hour(places: list[str], weather: str, midnight: bool) -> None:
    """Wear: one point a day everywhere; storms batter exposed places, rain a little. Wear
    stops at the wear floor."""
    hit = {"storm": 3, "rain": 0}.get(weather, 0)
    floor = int(defaults.WEAR_FLOOR)
    for place in places:
        loss = (1 if midnight else 0) + (hit if place in _EXPOSED else 0)
        if loss:
            change(place, -loss, floor=floor)
