"""One snapshot of the village per hour, for charts: needs, money, trust, talk, trouble."""

from __future__ import annotations

from collections import Counter
from typing import Any

from app.foundation.common_service import agents, mathstats
from app.foundation.database_service.repositories import (
    bodies,
    events,
    relationships,
    stats,
    world_state,
)
from app.insight.analytics_service.functions.metrics import gini

__all__ = ["history", "snapshot"]

_TALK = {"said", "asked", "whispered", "told", "announced", "group_said"}
_TROUBLE = {"insulted", "shoved", "punched", "stole", "broke_in", "vandalised"}
_KIND = {"helped", "taught", "treated", "gave", "thanked", "hugged", "forgave"}


def _trust() -> float | None:
    values = []
    for slug in agents.slugs():
        with agents.use(slug):
            values += [r["trust"] for r in relationships.all_rows()]
    return mathstats.mean(values)


def snapshot(round_no: int) -> dict[str, Any]:
    living = [b for b in bodies.all_bodies() if b.status != "faded"]
    last_hour = Counter(e["kind"] for e in events.of_round(round_no - 1))
    data = {
        "living": len(living),
        **{f"avg_{s}": mathstats.mean(getattr(b, s) for b in living)
           for s in ("health", "energy", "fullness", "mood", "social")},
        "credits": {b.slug: b.credits for b in living},
        "gini": gini([b.credits for b in living]),
        "treasury": world_state.get_int("treasury", 100),
        "avg_trust": _trust(),
        "talk": sum(last_hour[k] for k in _TALK),
        "trouble": sum(last_hour[k] for k in _TROUBLE),
        "kindness": sum(last_hour[k] for k in _KIND),
        "sick": sum(1 for b in living if b.sick),
    }  # fmt: skip
    stats.save_snapshot(round_no, data)
    return data


def history(limit: int = 500) -> list[dict[str, Any]]:
    return stats.snapshots(limit)
