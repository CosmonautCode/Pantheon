"""One snapshot of the village per hour, for charts: needs, money, trust, talk, trouble."""

from __future__ import annotations

import json
from collections import Counter
from typing import Any

from app.agent.llm_service import get_llm_manager
from app.foundation.common_service import agents, mathstats
from app.foundation.database_service.repositories import (
    bodies,
    events,
    metric_flows,
    relationships,
    stats,
    world_state,
)
from app.insight.analytics_service.functions.metrics import gini
from app.world.economy_service import get_economy_manager

__all__ = ["CRIMES", "EXPRESSION", "history", "snapshot"]

_TALK = {"said", "asked", "whispered", "told", "announced", "group_said"}
_TROUBLE = {"insulted", "shoved", "punched", "stole", "broke_in", "vandalised"}
_KIND = {"helped", "taught", "treated", "gave", "thanked", "hugged", "forgave"}
CRIMES = ("insulted", "shoved", "punched", "stole", "broke_in", "vandalised")
EXPRESSION = ("announced", "notice_posted", "article_written", "letter_sent", "commented",
              "group_said")  # fmt: skip


def _trust() -> list[int]:
    values = []
    for slug in agents.slugs():
        with agents.use(slug):
            values += [r["trust"] for r in relationships.all_rows()]
    return values


def snapshot(round_no: int) -> dict[str, Any]:
    living = bodies.living()
    llm = get_llm_manager().stats()
    last_hour = Counter(e["kind"] for e in events.of_round(round_no - 1))
    flows = metric_flows.for_round(round_no - 1)
    trust = _trust()
    worked = Counter(e["place"] for e in events.of_round(round_no - 1) if e["kind"] == "worked")
    data = {
        "living": len(living),
        **{f"avg_{s}": mathstats.mean(getattr(b, s) for b in living)
           for s in ("health", "energy", "fullness", "mood", "social")},
        "credits": {b.slug: b.credits for b in living},
        "gini": gini([b.credits for b in living]),
        "treasury": get_economy_manager().treasury(),
        "avg_trust": mathstats.mean(trust),
        "trust_min": min(trust, default=None),
        "trust_max": max(trust, default=None),
        "shifts": dict(worked),
        # Running totals: the charts take the change from one hour to the next.
        "treasury_flow": json.loads(world_state.get("treasury_flow") or '{"in": 0, "out": 0}'),
        "promises": dict(stats.status_counts("promises")),
        "complaints": dict(stats.status_counts("complaints")),
        "talk": sum(last_hour[k] for k in _TALK),
        "trouble": sum(last_hour[k] for k in _TROUBLE),
        "kindness": sum(last_hour[k] for k in _KIND),
        "sick": sum(1 for b in living if b.sick),
        "collapses": last_hour["collapsed"],
        **flows,
        "crimes": {k: last_hour[k] for k in CRIMES},
        "expression": {k: last_hour[k] for k in EXPRESSION},
        "model": {k: llm[k] for k in ("calls", "ok", "tokens", "rate_limited")}
        | {"errors": sum(llm["errors"].values()), "waited_s": llm["waited_rate_s"]
           + llm["waited_backoff_s"]},
        "bodies": {
            b.slug: {"place": b.place, "status": b.status, "health": b.health,
                     "energy": b.energy, "fullness": b.fullness, "mood": b.mood,
                     "social": b.social, "cash": b.credits, "intention": b.intention}
            for b in bodies.all_bodies()
        },
    }  # fmt: skip
    stats.save_snapshot(round_no, data)
    return data


def history(limit: int = 500) -> list[dict[str, Any]]:
    return stats.snapshots(limit)
