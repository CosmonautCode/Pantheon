"""The Chronicle (plan 39, feature 16): the run as a book, a chapter for each day. The day in brief
is the text the Printer wrote that night; everything under it is an event from the log, with its
number, so nothing in the book is made up."""

from __future__ import annotations

from typing import Any

from app.foundation.common_service import agents, village_time
from app.foundation.database_service.repositories import bodies, events, world_state
from app.insight.analytics_service.functions import highlights
from app.world.map_service import get_map_manager

__all__ = ["book"]

_MOMENTS, _QUOTES, _WORTH = 9, 3, 22
_SPEECH = frozenset({"said", "asked", "announced", "told"})


def _chapter(day: int, found: list[dict[str, Any]], seed: int) -> dict[str, Any]:
    worth = [e for e in found if highlights.WEIGHTS.get(e["kind"], 0) >= _WORTH and e["text"]]
    noon = village_time.round_at(day, 12)
    maps = get_map_manager()
    return {
        "day": day, "weather": maps.weather(seed, max(0, noon)),
        "season": maps.season(max(0, noon)), "summary": world_state.get(f"summary:{day}"),
        "moments": highlights.best(worth, _MOMENTS),
        "quotes": highlights.lines([e for e in found if e["kind"] in _SPEECH], day, _QUOTES),
    }  # fmt: skip


def _people() -> list[dict[str, Any]]:
    """Everyone who lived here, and how it ended for those it ended for."""
    ended = {e["actor"]: e for kind in ("died", "faded") for e in events.latest(1000, kind=kind)}
    found = []
    for body in bodies.all_bodies():
        end = ended.get(body.slug) if body.is_dead else None
        who = agents.profile(body.slug)
        found.append({"slug": body.slug, "name": body.name, "role": who.role, "colour": who.colour,
                      "died": village_time.label(end["round"]) if end else None})  # fmt: skip
    return found


def book(round_no: int) -> dict[str, Any]:
    """Every day so far; the one under way is the last chapter."""
    kinds = frozenset(highlights.WEIGHTS)
    by_day: dict[int, list[dict[str, Any]]] = {}
    for event in events.since(0, kinds):
        by_day.setdefault(village_time.day_of(event["round"]), []).append(event)
    seed, today = world_state.get_int("seed", 7), village_time.day_of(round_no)
    days = [_chapter(day, by_day.get(day, []), seed) for day in range(1, today + 1)]
    return {"time": village_time.label(round_no), "people": _people(),
            "chapters": [d for d in days if d["moments"] or d["quotes"] or d["summary"]],
            }  # fmt: skip
