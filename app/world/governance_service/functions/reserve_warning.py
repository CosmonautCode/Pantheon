"""A warning before a building dips into the Treasury's reserve (the user's rule of 2026-12-18:
warn, do not forbid). The first time a villager proposes a building that would take the Treasury
below its reserve, the proposal is not filed and they are warned. If they propose it again in a
later hour, it is filed: the warning prompts them to keep money back, it does not stop them."""

from __future__ import annotations

import json

from app.foundation.common_service.models.tools import Refused
from app.foundation.database_service.repositories import world_state
from app.world.construction_service import get_construction_manager

__all__ = ["warn"]

_KEY = "reserve_warnings"  # {"slug:kind": the round they were warned}


def warn(slug: str, kind: str, budget: int, round_no: int) -> None:
    """Raise ``Refused`` with the warning the first time; let a repeat in a later hour pass."""
    building = get_construction_manager()
    if budget <= building.room():
        return
    warned = json.loads(world_state.get(_KEY) or "{}")
    key = f"{slug}:{kind}"
    if key in warned and warned[key] < round_no:
        warned.pop(key)
        world_state.set_value(_KEY, json.dumps(warned))
        return
    warned.setdefault(key, round_no)
    world_state.set_value(_KEY, json.dumps(warned))
    what = kind.replace("_", " ")
    raise Refused(f"Warning, not filed yet: the {what} costs €{budget}. {building.room_text()} "
                  "Building it now leaves less for salaries, aid and repairs. If the village "
                  "still wants it, propose it again next hour.")  # fmt: skip
