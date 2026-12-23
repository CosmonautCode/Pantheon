"""The Farm's goats and hens (plan 39, feature 11; the user's choice of 2026-12-23: at the Farm
only). On a day someone works at the Farm they are fed, and each morning a fed goat gives a milk
and every two fed hens an egg, for whoever keeps the Farm. Unfed for two days they give nothing;
unfed for five, one is lost.

State: ``world_state["farm_animals"]`` {goats, hens, hungry}.
"""

from __future__ import annotations

import json
from typing import Any

from app import defaults
from app.foundation.common_service import village_time
from app.foundation.database_service.repositories import events, jobs, world_state

__all__ = ["GIVE_HOUR", "START", "give", "load", "settle"]

GIVE_HOUR = 6
START = {"goats": 3, "hens": 6, "hungry": 0}
STOP, LOSE = 2, 5  # unfed days after which they give nothing, and after which one is lost
_KEY = "farm_animals"


def load() -> dict[str, Any]:
    return {**START, **json.loads(world_state.get(_KEY) or "{}")}


def _save(found: dict[str, Any]) -> None:
    world_state.set_value(_KEY, json.dumps(found))


def settle() -> None:
    """The herd is there from the start, before the first hour, for the map to show."""
    if defaults.ANIMALS and not world_state.get(_KEY):
        _save(START)


def _fed(round_no: int) -> bool:
    """Somebody worked at the Farm in the last day."""
    worked = events.since(round_no - village_time.ROUNDS_PER_DAY, frozenset({"worked"}))
    return any(e["place"] == "farm" for e in worked)


def give(round_no: int, grant) -> dict[str, int]:
    """Each morning. ``grant(slug, kind, count)`` hands goods over; with no keeper of the Farm
    they go to the Market stall (``grant`` gets ``None``). Returns what was given."""
    if not defaults.ANIMALS:
        return {}
    settle()
    if village_time.hour_of(round_no) != GIVE_HOUR or round_no < 1:
        return {}
    found = load()
    found["hungry"] = 0 if _fed(round_no) else found["hungry"] + 1
    given: dict[str, int] = {}
    if found["hungry"] < STOP:
        given = {k: n for k, n in (("milk", found["goats"]), ("egg", found["hens"] // 2)) if n}
        keeper = jobs.keeper_of("farm")
        for kind, n in given.items():
            grant(keeper, kind, n)
    elif found["hungry"] >= LOSE and found["goats"] + found["hens"]:
        lost = "goats" if found["goats"] * 2 >= found["hens"] and found["goats"] else "hens"
        found[lost] -= 1
        found["hungry"] = STOP  # another one is lost after another few days without food
        events.append(round_no, "animal_lost", actor="farm", place="farm",
                      text=f"Nobody has fed the Farm's animals for days: a {lost[:-1]} is gone.",
                      data={"reach": "village"})  # fmt: skip
    _save(found)
    return given
