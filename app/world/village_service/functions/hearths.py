"""Fires that keep places warm in winter, and the village's pile of firewood (plan 39, feature 10).

State: ``world_state["hearths"]`` {place: the hour its fire goes out} and
``world_state["woodpile"]``, the logs anyone can buy from.
"""

from __future__ import annotations

import json

from app import defaults
from app.foundation.database_service.repositories import world_state

__all__ = ["add_wood", "feed", "pile", "take_wood", "warm"]


def _fires() -> dict[str, int]:
    return json.loads(world_state.get("hearths") or "{}")


def warm(place: str, round_no: int) -> bool:
    """Whether a fire burns at ``place`` in this hour."""
    return _fires().get(place, -1) > round_no


def feed(place: str, round_no: int) -> None:
    """Put one log on: it burns for ``FIREWOOD["burn"]`` hours. Fires long out are forgotten."""
    fires = {p: until for p, until in _fires().items() if until > round_no}
    fires[place] = max(round_no, fires.get(place, 0)) + int(defaults.FIREWOOD["burn"])
    world_state.set_value("hearths", json.dumps(fires))


def pile() -> int:
    return world_state.get_int("woodpile", 0)


def add_wood(count: int) -> int:
    """Logs for the pile, until it is full. Returns how many it took."""
    taken = max(0, min(count, int(defaults.FIREWOOD["pile"]) - pile()))
    if taken:
        world_state.set_value("woodpile", pile() + taken)
    return taken


def take_wood() -> bool:
    """One log off the pile. False when it is empty."""
    if pile() <= 0:
        return False
    world_state.set_value("woodpile", pile() - 1)
    return True
