"""Replay (doc 03): where everyone was, and in what state, at the end of any past round,
rebuilt from the event log alone.
"""

from __future__ import annotations

from typing import Any

from app.foundation.common_service import village_time
from app.foundation.database_service.repositories import bodies, events
from app.world.map_service import get_map_manager
from app.world.village_service.functions import clock

__all__ = ["at_round"]

# "faded" is the death event of saves from before doc 24.
_STATUS = {"slept": "asleep", "woke": "awake", "released": "awake", "fainted": "unconscious",
           "died": "dead", "faded": "dead"}  # fmt: skip


def _fold(state: dict[str, dict], event: dict) -> None:
    actor, kind, data = event["actor"], event["kind"], event["data"]
    if actor in state:
        if kind in ("moved", "fled") and data.get("to"):
            state[actor]["place"] = data["to"]
        elif kind == "broke_in" and event["place"]:
            state[actor]["place"] = event["place"]
        elif kind == "carried_body" and data.get("to"):
            state[actor]["place"] = data["to"]
        elif kind == "collapsed":
            state[actor].update(place="clinic", status="unconscious")
        if kind in _STATUS:
            state[actor]["status"] = _STATUS[kind]
    target = event["target"]
    jailed = kind == "detained" or (kind == "ruling" and "detained" in (event["text"] or ""))
    if jailed and target in state:
        state[target].update(place="watch_house", status="detained")


def at_round(round_no: int) -> dict[str, Any]:
    state = {b.slug: {"slug": b.slug, "name": b.name, "home": b.home, "place": b.home_place,
                      "status": "awake"} for b in bodies.all_bodies()}  # fmt: skip
    happened = []
    last = 0
    while batch := events.after(last, 1000):
        for event in batch:
            if event["round"] > round_no:
                break
            _fold(state, event)
            if event["round"] == round_no:
                happened.append(event)
        else:
            last = batch[-1]["id"]
            continue
        break
    weather = get_map_manager().weather(clock.seed(), round_no)
    return {
        "round": round_no, "time": village_time.label(round_no),
        "night": village_time.is_night(round_no), "weather": weather,
        "agents": list(state.values()), "events": happened,
    }  # fmt: skip
