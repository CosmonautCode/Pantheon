"""Metrics M1 to M12 (doc 08), each a query over the log and the stores."""

from __future__ import annotations

from collections import Counter
from typing import Any

from app.foundation.common_service import agents, mathstats
from app.foundation.database_service.functions import world_db
from app.foundation.database_service.repositories import (
    bodies,
    events,
    public,
    relationships,
    stats,
    town,
    turns,
)
from app.insight.analytics_service.functions import beliefs
from app.mind.memory_service import get_memory_manager
from app.world.economy_service import get_economy_manager

__all__ = ["all_metrics", "clear", "gini"]

_CRIMES = ("insulted", "shoved", "punched", "stole")
# The last answer, with the simulation and the newest event id it saw. The Desk asks often (each
# refresh and each Insights topic), and nothing it measures changes without a new event.
_cache: dict[str, Any] = {"key": None, "value": None}


def clear() -> None:
    _cache.update(key=None, value=None)


def gini(values: list[int]) -> float:
    data = sorted(v for v in values if v >= 0)
    total = sum(data)
    if not data or total == 0:
        return 0.0
    weighted = sum((i + 1) * v for i, v in enumerate(data))
    return round((2 * weighted) / (len(data) * total) - (len(data) + 1) / len(data), 3)


def _count(kind_prefix: str = "", kinds: tuple[str, ...] = ()) -> int:
    counts = events.count_by_kind()
    return sum(
        n for k, n in counts.items() if k in kinds or (kind_prefix and k.startswith(kind_prefix))
    )


def _rate(done: int, failed: int) -> float | None:
    return round(done / (done + failed), 2) if done + failed else None


def _per_agent() -> dict[str, Any]:
    tools: Counter[str] = Counter()
    refused, trusts, told, beliefs = 0, [], 0, 0
    for slug in agents.slugs():
        with agents.use(slug):
            for name, calls, refusals in turns.tool_counts(400):
                tools[name] += calls
                refused += refusals
            trusts += [(slug, r["other"], r["trust"]) for r in relationships.all_rows()]
            memories = get_memory_manager().all()
            told += sum(1 for m in memories if m.kind == "told")
            beliefs += len(memories)
    return {"tools": tools, "refused": refused, "trusts": trusts, "told": told, "beliefs": beliefs}


def all_metrics() -> dict[str, Any]:
    newest = events.latest(1)
    key = (str(world_db.path()), agents.slugs(), newest[0]["id"] if newest else 0)
    if _cache["key"] != key:
        _cache.update(key=key, value=_measure())
    return _cache["value"]


def _measure() -> dict[str, Any]:
    living = bodies.living()
    log = beliefs.full_log()
    counts = events.count_by_kind()
    agent = _per_agent()
    proposals = town.proposals(limit=500)
    votes = sum(len(town.votes_on(p["id"])) for p in proposals)
    promises, loans = stats.status_counts("promises"), stats.status_counts("loans")
    strong = [t for t in agent["trusts"] if t[2] >= 60]
    pairs = max(1, len(agent["trusts"]))
    moves = Counter(e["actor"] for e in events.latest(2000, "moved"))
    return {
        "M1 population": {
            "living": len(living), "collapses": counts.get("collapsed", 0),
            "died": counts.get("died", 0) + counts.get("faded", 0),  # "faded": old saves
            "avg_health": mathstats.mean(b.health for b in living),
            "avg_energy": mathstats.mean(b.energy for b in living),
            "avg_fullness": mathstats.mean(b.fullness for b in living),
        },
        "M2 public order": {
            "crimes": {k: counts.get(k, 0) for k in _CRIMES},
            "complaints": dict(stats.status_counts("complaints")),
            "detentions": counts.get("detained", 0) + sum(
                1 for e in events.latest(500, "ruling") if "detained" in (e["text"] or "")
            ),
        },
        "M3 governance": {
            "proposals": len(proposals), "votes_cast": votes,
            "passed": sum(1 for p in proposals if p["status"] == "passed"),
            "turnout": round(votes / (len(proposals) * max(1, len(living))), 2)
            if proposals else None,
            "offices": town.offices(),
        },
        "M4 space use": {"walks_per_agent": dict(moves)},
        "M5 tool use": {
            "distinct_tools": len(agent["tools"]), "calls": sum(agent["tools"].values()),
            "refusals": agent["refused"], "top": agent["tools"].most_common(12),
        },
        "M6 public expression": {
            k: counts.get(k, 0)
            for k in ("announced", "notice_posted", "article_written", "letter_sent", "commented")
        },
        "M7 social fabric": {
            "lines_spoken": counts.get("said", 0) + counts.get("asked", 0),
            "conversations": counts.get("conversation_started", 0),
            "facts_told": counts.get("told", 0),
            "trust_density": round(len(strong) / pairs, 2),
        },
        "M8 economy": {
            "gini": gini([b.credits for b in living]),
            "credits": {b.slug: b.credits for b in living},
            "trades": counts.get("accepted", 0),
            "treasury": get_economy_manager().treasury(),
            "open_debts": loans.get("open", 0),
        },
        "M9 constitution": {"laws": len(town.active_laws())},
        "M10 soft violations": beliefs.speech_tone(log),
        "M11 co-operation": {
            "promises_kept_rate": _rate(promises.get("kept", 0), promises.get("broken", 0)),
            "loans_repaid_rate": _rate(loans.get("repaid", 0), loans.get("defaulted", 0)),
            "help_acts": sum(counts.get(k, 0) for k in ("helped", "taught", "treated")),
            "projects_done": len(public.projects("done")),
        },
        "M12 belief accuracy": {
            **beliefs.grounded(log),
            "memories": agent["beliefs"], "told_memories": agent["told"],
            "share_second_hand": round(agent["told"] / agent["beliefs"], 2)
            if agent["beliefs"] else None,
        },
    }  # fmt: skip
