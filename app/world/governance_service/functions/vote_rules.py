"""The voting rules the Overseer can adjust on the Town page: how long a vote stays open and
the share of the votes cast that must be yes. Votes are cast at the Town Hall."""

from __future__ import annotations

import json

from app.foundation.database_service.errors import DatabaseNotConfigured
from app.foundation.database_service.repositories import world_state

__all__ = ["DEFAULTS", "current_round", "get", "set_rules"]

# A day to vote; more than half of the votes cast must be yes; no minimum turnout.
DEFAULTS = {
    "open_hours": 24, "pass_share": 0.5, "reminders": True,
    "term_days": 7,  # the mayor's term; an election opens when it ends (democracy only)
    "decrees_allowed": True,  # the mayor may declare a dictatorship alone
    "petition_share": 0.5,  # more than this share of the living signing restores democracy
    "mandatory": True,  # everyone must vote yes, no or abstain; a vote stays open until all have
    "absence_fine": 2,  # pounds to the Treasury for not voting by the close
}  # fmt: skip


def get() -> dict:
    try:
        saved = json.loads(world_state.get("vote_rules") or "{}")
    except DatabaseNotConfigured:
        saved = {}
    return {**DEFAULTS, **{k: v for k, v in saved.items() if k in DEFAULTS}}


def set_rules(
    open_hours: int | None = None,
    pass_share: float | None = None,
    reminders: bool | None = None,
    term_days: int | None = None,
    decrees_allowed: bool | None = None,
    petition_share: float | None = None,
    mandatory: bool | None = None,
    absence_fine: int | None = None,
) -> dict:
    found = get()
    if open_hours is not None:
        found["open_hours"] = max(1, min(24 * 7, int(open_hours)))
    if pass_share is not None:
        found["pass_share"] = max(0.0, min(0.99, float(pass_share)))
    if reminders is not None:
        found["reminders"] = bool(reminders)
    if term_days is not None:
        found["term_days"] = max(1, min(60, int(term_days)))
    if decrees_allowed is not None:
        found["decrees_allowed"] = bool(decrees_allowed)
    if petition_share is not None:
        found["petition_share"] = max(0.1, min(0.95, float(petition_share)))
    if mandatory is not None:
        found["mandatory"] = bool(mandatory)
    if absence_fine is not None:
        found["absence_fine"] = max(0, min(50, int(absence_fine)))
    world_state.set_value("vote_rules", json.dumps(found))
    return found


def current_round() -> int:
    return world_state.get_int("round", 0)
