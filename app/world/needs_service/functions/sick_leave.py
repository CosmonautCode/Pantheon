"""Sick days (plan 14 E11): after a faint, a collapse or treatment, a villager is told to rest
at home for 12 hours. Working anyway costs mood and health; public servants keep their salary."""

from __future__ import annotations

import json

from app import defaults
from app.foundation.common_service import village_time
from app.foundation.database_service.repositories import world_state

__all__ = ["LEAVE_HOURS", "PENALTY", "on_leave", "start", "todo"]

LEAVE_HOURS = defaults.SICK_LEAVE_HOURS
PENALTY = defaults.SICK_LEAVE_PENALTY  # a shift worked while on sick leave


def _load() -> dict[str, int]:
    return json.loads(world_state.get("sick_leave") or "{}")


def start(slug: str, round_no: int) -> None:
    found = _load()
    found[slug] = max(found.get(slug, 0), round_no + LEAVE_HOURS)
    world_state.set_value("sick_leave", json.dumps(found))


def on_leave(round_no: int) -> set[str]:
    return {s for s, until in _load().items() if until > round_no}


def todo(slug: str, round_no: int) -> list[str]:
    until = _load().get(slug, 0)
    if until <= round_no:
        return []
    end = village_time.label(until).split(", ")[-1]
    return [f"Sick leave until {end}: rest at home. Working now costs you mood and health."]
