"""Which tools a turn offers: tier, place and opening, the agent's state, flags and laws."""

from __future__ import annotations

from app.agent.tool_service.functions import registry
from app.foundation.common_service.models.tools import ToolDef, TurnView

__all__ = ["allowed", "for_turn"]


def allowed(defn: ToolDef, view: TurnView) -> bool:
    if defn.name in view.banned:
        return False
    if view.status not in defn.statuses or view.kind not in defn.kinds:
        return False
    if defn.places:
        here = view.place.split("_")[0] if view.place.startswith("home_") else view.place
        if here not in defn.places or not view.place_open:
            return False
    return defn.needs <= view.flags


def for_turn(view: TurnView) -> list[ToolDef]:
    return [defn for defn in registry.all_defs() if allowed(defn, view)]
