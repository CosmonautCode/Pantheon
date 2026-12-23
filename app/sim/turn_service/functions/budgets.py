"""Turn budgets (doc 03): actions and village minutes per turn kind. Settings at start-up."""

from __future__ import annotations

from app.foundation.common_service.models.tools import REGULAR_ONLY
from app.world.map_service import get_map_manager

__all__ = ["configure", "for_kind", "for_turn", "reset"]

_DEFAULTS = {
    "regular": (10, 60),
    "boost": (10, 60),
    "reaction": (2, 10),
    "conversation": (3, 5),
    "event_leader": (6, 30),
    "event_attendee": (2, 10),
}
_budgets = dict(_DEFAULTS)


def configure(*, regular_calls: int, reaction_calls: int) -> None:
    _budgets["regular"] = (regular_calls, 60)
    _budgets["boost"] = (regular_calls, 60)
    _budgets["reaction"] = (reaction_calls, 10)


def reset() -> None:
    _budgets.clear()
    _budgets.update(_DEFAULTS)


def for_kind(kind: str) -> tuple[int, int]:
    """``(actions, minutes)``. ``end_turn`` costs no action (its ``ToolDef`` is free), so a
    turn whose actions are used up can still end."""
    calls, minutes = _budgets.get(kind, _budgets["regular"])
    return calls, minutes


def for_turn(kind: str, slug: str, round_no: int) -> tuple[int, int]:
    """``for_kind``, less the minutes ``slug`` spent finishing last hour's walk."""
    calls, minutes = for_kind(kind)
    if kind in REGULAR_ONLY:
        minutes = max(0, minutes - get_map_manager().late(slug, round_no))
    return calls, minutes
