"""The sleep rules the Overseer can adjust on the Town page: the bedtime hours and the energy
at which a fainted villager wakes. Stored as JSON in ``world_state``."""

from __future__ import annotations

import json

from app.foundation.common_service import village_time
from app.foundation.database_service.errors import DatabaseNotConfigured
from app.foundation.database_service.repositories import world_state

__all__ = ["DEFAULTS", "LOW_ENERGY", "NIGHT_TALK_ENERGY", "get", "is_bedtime", "set_rules"]

# Bedtime runs from 22:00 up to (not including) 05:00; a faint ends at 40 energy.
DEFAULTS = {"bed_from": 22, "bed_to": 5, "faint_wake": 40}
LOW_ENERGY = 25  # below this, the "where" layer warns of a faint
NIGHT_TALK_ENERGY = 20  # below this at night, nobody pulls you into talk


def get() -> dict:
    try:
        saved = json.loads(world_state.get("needs_rules") or "{}")
    except DatabaseNotConfigured:
        saved = {}
    return {**DEFAULTS, **{k: v for k, v in saved.items() if k in DEFAULTS}}


def set_rules(
    bed_from: int | None = None,
    bed_to: int | None = None,
    faint_wake: int | None = None,
) -> dict:
    found = get()
    if bed_from is not None:
        found["bed_from"] = max(0, min(23, int(bed_from)))
    if bed_to is not None:
        found["bed_to"] = max(0, min(23, int(bed_to)))
    if faint_wake is not None:
        found["faint_wake"] = max(1, min(100, int(faint_wake)))
    world_state.set_value("needs_rules", json.dumps(found))
    return found


def is_bedtime(round_no: int) -> bool:
    """True from ``bed_from`` up to ``bed_to`` (the span may cross midnight)."""
    rules = get()
    start, end, hour = rules["bed_from"], rules["bed_to"], village_time.hour_of(round_no)
    if start == end:
        return False
    return start <= hour < end if start < end else hour >= start or hour < end
