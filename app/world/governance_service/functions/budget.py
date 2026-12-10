"""The weekly budget (plan 14 E13). With a council sitting, the governor proposes each week how
much may go to aid (Treasury payments to villagers) and to repairs (public jobs); the council
approves it. Spending past a cap is refused. Without a council there is no budget."""

from __future__ import annotations

import json

from app.foundation.common_service import village_time
from app.foundation.common_service.models.tools import Refused
from app.foundation.database_service.repositories import world_state

__all__ = ["CATEGORIES", "charge", "current", "is_monday", "set_budget", "week_of"]

CATEGORIES = ("aid", "repairs")


def week_of(round_no: int) -> int:
    return (village_time.day_of(round_no) - 1) // 7


def is_monday(round_no: int) -> bool:
    return (village_time.day_of(round_no) - 1) % 7 == 0


def current(round_no: int) -> dict | None:
    found = json.loads(world_state.get("budget") or "null")
    if not found:
        return None
    if found["week"] != week_of(round_no):  # last week's budget carries on, spending resets
        found = {**found, "week": week_of(round_no), "spent": {c: 0 for c in CATEGORIES}}
        world_state.set_value("budget", json.dumps(found))
    return found


def set_budget(aid: int, repairs: int, round_no: int) -> dict:
    found = {"week": week_of(round_no), "caps": {"aid": max(0, aid), "repairs": max(0, repairs)},
             "spent": {c: 0 for c in CATEGORIES}}  # fmt: skip
    world_state.set_value("budget", json.dumps(found))
    return found


def charge(category: str, amount: int, round_no: int, council_sits: bool) -> None:
    """Count ``amount`` against this week's cap; refuse past it. No council: no caps."""
    found = current(round_no) if council_sits else None
    if found is None:
        return
    left = found["caps"][category] - found["spent"][category]
    if amount > left:
        raise Refused(f"This week's budget has €{left} left for {category}. Ask the council "
                      "for a new budget.")  # fmt: skip
    found["spent"][category] += amount
    world_state.set_value("budget", json.dumps(found))
