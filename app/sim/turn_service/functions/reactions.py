"""Step 9: who reacts to a turn's events (doc 03 reactions and their guards).

Module-level state: reactions used per agent this round.
"""

from __future__ import annotations

from collections import Counter

from app.foundation.database_service.repositories import bodies, events
from app.sim.turn_service.functions import blocks

__all__ = ["PER_ROUND", "REACTIVE", "new_round", "queue"]

PER_ROUND = 3
REACTIVE = {
    "said", "asked", "whispered", "hugged", "gave", "offered", "requested", "shoved",
    "punched", "insulted", "conversation_asked", "promised", "lent", "thanked", "apologised",
    "taught", "helped", "treated", "invited", "proposed_trade",
}  # fmt: skip
_used: Counter[str] = Counter()


def new_round() -> None:
    _used.clear()


def queue(event_ids: list[int], *, from_reaction: bool) -> list[tuple[str, list[dict]]]:
    """``(slug, trigger events)`` to run as reactions, in order. Reactions never chain."""
    if from_reaction:
        return []
    found: dict[str, list[dict]] = {}
    for event_id in event_ids:
        event = events.get(event_id)
        if not event or event["kind"] not in REACTIVE or not event["target"]:
            continue
        target = event["target"]
        body = bodies.get(target)
        if body is None or body.status != "awake" or _used[target] >= PER_ROUND:
            continue
        if blocks.avoids(target, event["actor"]):
            continue
        found.setdefault(target, []).append(event)
    for slug in found:
        _used[slug] += 1
    return list(found.items())
