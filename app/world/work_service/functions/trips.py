"""Fishing trips (plan 39, feature 11; as the user chose on 2026-12-23). From the Harbour up to
three villagers go out to sea for three hours and take no turns meanwhile. Each brings back twice
what the pier gives. In a storm the catch is lost one time in four and the boat one time in ten.
A lost crew is gone from the island until someone at the Harbour finds them; whoever is not found
by the next morning has drowned.

State: ``world_state["fishing_trips"]`` [{id, crew, start, end, status}]: status ``out``, ``lost``,
``back``.
"""

from __future__ import annotations

import json
from typing import Any

from pydantic_ai import RunContext

from app import defaults
from app.foundation.common_service import agents, seeded, village_time
from app.foundation.common_service.models.tools import REGULAR_ONLY, Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import bodies, events, metric_flows, world_state
from app.world.item_service import get_item_manager
from app.world.map_service import get_map_manager
from app.world.needs_service import get_needs_manager

__all__ = ["CREW", "HOURS", "TOOLS", "at_sea", "flags", "go_fishing", "load", "on_round",
           "search_sea"]  # fmt: skip

_KEY, _PORT = "fishing_trips", frozenset({"port"})
CREW, HOURS, PIER_TIMES = 3, 3, 2
LOSE_CATCH, LOSE_BOAT, FIND = 0.25, 0.1, 0.35
DROWN_HOUR = 6


def load() -> list[dict[str, Any]]:
    return json.loads(world_state.get(_KEY) or "[]")


def _save(found: list[dict[str, Any]]) -> None:
    world_state.set_value(_KEY, json.dumps([t for t in found if t["status"] != "back"][-12:]))


def at_sea(round_no: int) -> set[str]:
    """Who is out on a trip now: they take no turn."""
    return {s for t in load() if t["status"] == "out" and t["start"] < round_no <= t["end"]
            for s in t["crew"]}  # fmt: skip


def _first(slug: str) -> str:
    return agents.name_of(slug).split()[0]


async def go_fishing(ctx: RunContext[TurnRun]) -> str:
    """Go out to sea in the fishing boat for three hours, with up to two others who set out this
    hour. Each brings back twice what the pier gives. A storm can cost the catch, or the boat."""
    run, found = ctx.deps, load()
    if any(run.slug in t["crew"] and t["status"] != "back" for t in found):
        raise Refused("You are already on a trip.")
    trip = next((t for t in found if t["start"] == run.round and t["status"] == "out"), None)
    if trip and len(trip["crew"]) >= CREW:
        raise Refused(f"The boat holds {CREW} and is full.")
    if trip is None:
        if any(t["status"] == "out" for t in found):
            raise Refused("The fishing boat is out at sea.")
        trip = {"id": max((t["id"] for t in found), default=0) + 1, "crew": [], "start": run.round,
                "end": run.round + HOURS, "status": "out"}  # fmt: skip
        found.append(trip)
    trip["crew"].append(run.slug)
    _save(found)
    others = [_first(s) for s in trip["crew"] if s != run.slug]
    events.record(run, "set_sail", f"{_first(run.slug)} went out fishing"
                  + (f" with {' and '.join(others)}." if others else "."),
                  data={"trip": trip["id"]})  # fmt: skip
    run.calls_left = 0  # out at sea: the turn is over
    return f"You row out. You are back at {village_time.label(trip['end'])}."


def _catch(round_no: int) -> int:
    per_hour = defaults.FISH_CHANCE * get_map_manager().season_yield("port", round_no)
    return max(1, round(PIER_TIMES * HOURS * per_hour))


def _storm(trip: dict[str, Any]) -> bool:
    maps, seed = get_map_manager(), world_state.get_int("seed", 7)
    return any(maps.weather(seed, r) == "storm" for r in range(trip["start"], trip["end"]))


def _come_back(trip: dict[str, Any], round_no: int) -> None:
    rng = seeded.rng(world_state.get_int("seed", 7), trip["start"], "trip", str(trip["id"]))
    names = " and ".join(_first(s) for s in trip["crew"])
    if _storm(trip) and rng.random() < LOSE_BOAT:
        trip["status"] = "lost"
        for slug in trip["crew"]:
            bodies.update(slug, status="away")
        events.append(round_no, "boat_lost", actor="sea", place="port",
                      text=f"The fishing boat with {names} has not come back from the storm. "
                      "Anyone at the Harbour can go out and search (search_sea).",
                      data={"reach": "village", "crew": trip["crew"]})  # fmt: skip
        return
    trip["status"] = "back"
    if _storm(trip) and rng.random() < LOSE_CATCH:
        text = f"{names} came back from the storm soaked, and the catch went overboard."
    else:
        each = _catch(round_no)
        for slug in trip["crew"]:
            try:
                made = get_item_manager().grant(slug, "fish", each)
            except Refused:
                made = 0
            metric_flows.add(round_no, food_produced=made)
        text = f"{names} came back from sea with {each} fish each."
    events.append(round_no, "trip_back", actor="sea", place="port", text=text,
                  data={"reach": "village", "crew": trip["crew"]})  # fmt: skip


def _found(trip: dict[str, Any], slugs: list[str], round_no: int, finder: str | None) -> None:
    for slug in slugs:
        bodies.update(slug, status="awake", place="port")
        bodies.add_stats(slug, fullness=-20, warmth=-25, energy=-30)
    trip["crew"] = [s for s in trip["crew"] if s not in slugs]
    if not trip["crew"]:
        trip["status"] = "back"
    who = f" by {_first(finder)}" if finder else ""
    events.append(round_no, "crew_found", actor=finder or "sea", place="port",
                  text=f"{' and '.join(_first(s) for s in slugs)} were found at sea{who}, cold "
                  "and hungry, and brought home.", data={"reach": "village"})  # fmt: skip


async def search_sea(ctx: RunContext[TurnRun]) -> str:
    """Go out and search the sea for the lost fishing boat."""
    run, found = ctx.deps, load()
    trip = next((t for t in found if t["status"] == "lost"), None)
    if trip is None:
        raise Refused("Nobody is lost at sea.")
    events.record(run, "searched_sea", f"{_first(run.slug)} searched the sea for the lost boat.")
    rng = seeded.rng(world_state.get_int("seed", 7), run.round, "search", run.slug)
    if rng.random() >= FIND:
        return "You search for hours and find nothing but grey water."
    _found(trip, list(trip["crew"]), run.round, run.slug)
    _save(found)
    return "You find them clinging to the wreck, and bring them home!"


def on_round(round_no: int) -> None:
    """Trips come home at their hour; at 06:00 a crew lost since the day before drowns."""
    found = load()
    for trip in found:
        if trip["status"] == "out" and round_no >= trip["end"]:
            _come_back(trip, round_no)
        elif trip["status"] == "lost" and village_time.hour_of(round_no) == DROWN_HOUR:
            if round_no - trip["end"] < village_time.ROUNDS_PER_DAY // 2:
                continue  # lost late in the night: the search goes on until the next morning
            for slug in trip["crew"]:
                body = bodies.get(slug)
                if body and not body.is_dead:
                    bodies.update(slug, status="awake", place="port")
                    get_needs_manager().die(bodies.get(slug), round_no, "drowned at sea")
            trip["status"] = "back"
    _save(found)


def flags(run: TurnRun) -> set[str]:
    return {"boat_lost"} if any(t["status"] == "lost" for t in load()) else set()


TOOLS = (
    ToolDef(go_fishing, tier="place", places=_PORT, minutes=10, kinds=REGULAR_ONLY),
    ToolDef(search_sea, tier="place", places=_PORT, needs=frozenset({"boat_lost"}), minutes=60,
            kinds=REGULAR_ONLY),
)
