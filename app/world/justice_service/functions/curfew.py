"""The curfew (doc 34 section 5): while a curfew law is in force, a villager awake and away
from home in its hours is caught once a night; the village charges it (``broke_curfew``, a
crime in ``defaults.CRIMES``). In a dictatorship the ruler is exempt."""

from __future__ import annotations

import json

from app.foundation.common_service import agents, village_time
from app.foundation.database_service.repositories import bodies, events, town, world_state

__all__ = ["in_force", "on_round"]


def _ruler() -> str | None:
    nation = json.loads(world_state.get("nations") or "{}").get("halden", {})
    return town.holder("mayor") if nation.get("regime") == "dictatorship" else None


def in_force(hour: int) -> bool:
    for law in town.laws_of("curfew"):
        start, end = int(law["data"].get("from", 21)), int(law["data"].get("to", 6))
        if (start <= hour < end) if start <= end else (hour >= start or hour < end):
            return True
    return False


def on_round(round_no: int) -> list[str]:
    hour = village_time.hour_of(round_no)
    if not in_force(hour):
        return []
    night = village_time.day_of(round_no - 12)  # one night spans midnight
    caught = json.loads(world_state.get("curfew_caught") or "{}")
    seen = set(caught.get("slugs", [])) if caught.get("night") == night else set()
    ruler, found = _ruler(), []
    for body in bodies.all_bodies():
        if (
            body.is_dead
            or body.status != "awake"
            or agents.is_player(body.slug)
            or body.slug == ruler
            or body.slug in seen
            or body.place == body.home_place
        ):
            continue  # fmt: skip
        events.append(round_no, "broke_curfew", actor=body.slug, target="village",
                      place=body.place, text=f"{body.name} was out of doors after the curfew.",
                      data={"reach": "village"})  # fmt: skip
        seen.add(body.slug)
        found.append(body.slug)
    world_state.set_value("curfew_caught", json.dumps({"night": night, "slugs": sorted(seen)}))
    return found
