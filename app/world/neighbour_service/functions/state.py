"""What the world remembers of the neighbour: ``world_state["neighbour"]``."""

from __future__ import annotations

import json
from typing import Any

from app import defaults
from app.foundation.common_service import seeded
from app.foundation.database_service.repositories import events, world_state
from app.world.neighbour_service.functions import model

__all__ = ["KEEP", "active", "change_regard", "load", "save", "tell"]

_KEY, KEEP = "neighbour", 40  # lines of history


def active() -> bool:
    return bool(defaults.NEIGHBOUR)


def load() -> dict[str, Any]:
    raw = world_state.get(_KEY)
    if raw:
        return json.loads(raw)
    return model.first(seeded.rng(world_state.get_int("seed", 7), 0, "neighbour"))


def save(state: dict[str, Any]) -> None:
    world_state.set_value(_KEY, json.dumps(state))


def change_regard(state: dict[str, Any], amount: int) -> None:
    """What they think of us, -100 to 100."""
    state["regard"] = max(-100, min(100, state["regard"] + amount))


def tell(state: dict[str, Any], round_no: int, kind: str, text: str, **data: Any) -> None:
    """Everyone hears it, and it goes into the history between the two islands."""
    state["history"] = [*state["history"], {"round": round_no, "text": text}][-KEEP:]
    events.append(round_no, kind, actor="neighbour", place="town_hall", text=text,
                  data={"reach": "village", **data})  # fmt: skip
