"""What the world remembers of each nation: Malden in ``world_state["neighbour"]`` (the key from
when it was the only one, Kastri) and Altis in ``world_state["altis"]``."""

from __future__ import annotations

import json
from typing import Any

from app import defaults
from app.foundation.common_service import seeded
from app.foundation.database_service.repositories import events, world_state
from app.world.neighbour_service.functions import altis_model, model

__all__ = ["KEEP", "NATIONS", "active", "change_regard", "load", "save", "tell"]

KEEP = 40  # lines of history
NATIONS = ("malden", "altis")
_KEYS = {"malden": "neighbour", "altis": "altis"}
_FIRST = {"malden": model.first, "altis": altis_model.first}
_SEEDS = {"malden": "neighbour", "altis": "altis"}


def active() -> bool:
    return bool(defaults.NEIGHBOUR)


def load(nation: str = "malden") -> dict[str, Any]:
    raw = world_state.get(_KEYS[nation])
    if raw:
        return _named(json.loads(raw))
    return _FIRST[nation](seeded.rng(world_state.get_int("seed", 7), 0, _SEEDS[nation]))


def _named(state: dict[str, Any]) -> dict[str, Any]:
    """A world made when the neighbour was Kastri: it is Malden now, with its figures and past."""
    if "id" not in state:
        state.update(id="malden", name="Malden", full="Malden Free Traders")
    return state


def save(state: dict[str, Any]) -> None:
    world_state.set_value(_KEYS[state.get("id", "malden")], json.dumps(state))


def change_regard(state: dict[str, Any], amount: int) -> None:
    """What they think of us, -100 to 100."""
    state["regard"] = max(-100, min(100, state["regard"] + amount))


def tell(state: dict[str, Any], round_no: int, kind: str, text: str, **data: Any) -> None:
    """Everyone hears it, and it goes into the history between us."""
    state["history"] = [*state["history"], {"round": round_no, "text": text}][-KEEP:]
    nation = state.get("id", "malden")
    events.append(round_no, kind, actor="neighbour", place="town_hall", text=text,
                  data={"reach": "village", "nation": nation, **data})  # fmt: skip
