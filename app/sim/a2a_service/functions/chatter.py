"""Talk feeds the social need: a line said to someone lifts both speaker and listener.

The per-hour tally lives in ``world_state`` (key ``social_talk``) so the cap holds across
turns and restarts; a new round starts a new tally.
"""

from __future__ import annotations

import json

from app.foundation.database_service.repositories import bodies, world_state

__all__ = ["SOCIAL_CAP", "SOCIAL_PER_LINE", "talked"]

SOCIAL_PER_LINE = 3
SOCIAL_CAP = 9  # most social one villager gains from talk in one hour


def talked(speaker: str, listener: str, round_no: int) -> None:
    """Raise social for both, each within their cap for this hour."""
    tally = json.loads(world_state.get("social_talk") or "{}")
    given: dict[str, int] = tally.get("given", {}) if tally.get("round") == round_no else {}
    for slug in (speaker, listener):
        gain = min(SOCIAL_PER_LINE, SOCIAL_CAP - given.get(slug, 0))
        if gain > 0:
            bodies.add_stats(slug, social=gain)
            given[slug] = given.get(slug, 0) + gain
    world_state.set_value("social_talk", json.dumps({"round": round_no, "given": given}))
