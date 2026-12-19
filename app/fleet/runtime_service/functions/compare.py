"""Two simulations side by side (plan 39, feature 17): the figures of each day, and what happened
first in each after the moment they parted. Both are only read."""

from __future__ import annotations

import statistics
from typing import Any

from app.config import Settings
from app.fleet.runtime_service.functions import simulations
from app.foundation.common_service import village_time
from app.foundation.database_service.functions import peek
from app.sim.narrator_service import get_narrator_manager

__all__ = ["compare"]

FIRST = 12  # events shown for each side


def _day(hours: list[dict[str, Any]]) -> dict[str, Any]:
    """One day's figures, as it ended; crimes are counted over the whole day."""
    everyone = hours[-1].get("bodies", {}).values()
    living = [b for b in everyone if b["status"] not in ("dead", "away")]

    def mean(key: str) -> int:
        return round(statistics.mean(b[key] for b in living)) if living else 0

    return {"living": len(living), "cash": sum(b["cash"] for b in living),
            "mood": mean("mood"), "fullness": mean("fullness"),
            "treasury": hours[-1].get("treasury"),
            "crimes": sum(sum(h.get("crimes", {}).values()) for h in hours)}  # fmt: skip


def _days(hours: list[dict[str, Any]]) -> dict[int, dict[str, Any]]:
    by_day: dict[int, list[dict[str, Any]]] = {}
    for hour in hours:
        by_day.setdefault(village_time.day_of(hour["round"]), []).append(hour)
    return {day: _day(found) for day, found in by_day.items()}


def _parted(a: dict[str, Any], b: dict[str, Any]) -> int:
    """The hour the two parted: where one left the other, or both left the same world."""
    for x, y in ((a, b), (b, a)):
        if (x.get("parent") or {}).get("id") == y["id"]:
            return x["parent"]["round"]
    left, right = a.get("parent") or {}, b.get("parent") or {}
    if left and left.get("id") == right.get("id"):
        return min(left["round"], right["round"])
    return 0


def compare(settings: Settings, first: str, second: str) -> dict[str, Any]:
    """Raises ``KeyError`` for an unknown simulation."""
    metas = [simulations.meta(settings, sim_id) for sim_id in (first, second)]
    worlds = [simulations.folder_settings(settings, m["id"]).WORLD_PATH for m in metas]
    parted, news = _parted(*metas), get_narrator_manager().news_kinds()
    sides = [_days(peek.hours(world)) for world in worlds]
    return {
        "parted": parted, "parted_at": village_time.label(parted),
        "sims": [{"id": m["id"], "name": m["name"]} for m in metas],
        "days": [{"day": day, "sides": [side.get(day) for side in sides]}
                 for day in sorted(set(sides[0]) | set(sides[1]))],
        "first": [[{**e, "time": village_time.label(e["round"])}
                   for e in peek.events(world, parted, news, FIRST)] for world in worlds],
    }  # fmt: skip
