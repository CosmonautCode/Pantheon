"""The Overseer's avatar (decision D5, phase 8): the Overseer may appear at a place and speak.
Everyone in earshot hears it, as any speech. The Viewer draws the figure while it is there.
"""

from __future__ import annotations

import json

from app.foundation.database_service.repositories import events, world_state
from app.world.map_service import get_map_manager
from app.world.village_service import get_village_manager

__all__ = ["STAY_ROUNDS", "appear", "where"]

STAY_ROUNDS = 2


def appear(place: str, text: str | None) -> int:
    key = get_map_manager().resolve(place)
    if key is None:
        raise KeyError(place)
    round_no = get_village_manager().current_round()
    world_state.set_value(
        "overseer_at", json.dumps({"place": key, "until": round_no + STAY_ROUNDS})
    )
    line = " ".join((text or "").split())[:400]
    said = f' It says: "{line}"' if line else ""
    return events.append(
        round_no, "overseer_appeared", actor="overseer", place=key,
        text=f"A figure in shimmering green stands at {get_map_manager().place(key).name}.{said}",
        data={"line": line, "to": key},
    )  # fmt: skip


def where() -> str | None:
    found = json.loads(world_state.get("overseer_at") or "null")
    if not found or found["until"] <= get_village_manager().current_round():
        return None
    return found["place"]
