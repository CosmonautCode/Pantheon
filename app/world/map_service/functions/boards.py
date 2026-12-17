"""Boarded-up homes (doc 35, the user's rule of 2026-12-17). A villager at home nails boards over
the windows and the door. Until someone inside takes them down, nobody goes in or out, and no
zombie can reach them.

State: ``world_state["boarded"]`` {place: round it was boarded}.
"""

from __future__ import annotations

import json

from app.foundation.database_service.repositories import bodies, world_state

__all__ = ["all_", "board", "boarded", "tidy", "unboard"]


def all_() -> dict[str, int]:
    return json.loads(world_state.get("boarded") or "{}")


def _save(found: dict[str, int]) -> None:
    world_state.set_value("boarded", json.dumps(found))


def boarded(place: str | None) -> bool:
    return place in all_()


def board(place: str, round_no: int) -> None:
    _save({**all_(), place: round_no})


def unboard(place: str) -> None:
    found = all_()
    if found.pop(place, None) is not None:
        _save(found)


def tidy() -> list[str]:
    """Boards with nobody alive behind them come down (nobody inside could ever take them down).
    Returns the places opened."""
    opened = [p for p in all_() if not any(b.status not in ("dead", "away", "zombie")
                                           for b in bodies.at_place(p))]  # fmt: skip
    for place in opened:
        unboard(place)
    return opened
