"""The whole village in one dictionary, for the Viewer and the API."""

from __future__ import annotations

import json
from typing import Any

from app.foundation.common_service import village_time
from app.foundation.database_service.repositories import bodies, world_state
from app.world.map_service import get_map_manager
from app.world.village_service.functions import boat, clock, closures, conditions

__all__ = ["snapshot"]


def snapshot(*, include_map: bool = True) -> dict[str, Any]:
    maps = get_map_manager()
    round_no = clock.current_round()
    weather = maps.weather(clock.seed(), round_no)
    data: dict[str, Any] = {
        "round": round_no,
        "day": village_time.day_of(round_no),
        "hour": village_time.hour_of(round_no),
        "time": village_time.label(round_no),
        "night": village_time.is_night(round_no),
        "weather": weather,
        "paused": clock.is_paused(),
        "boat": boat.docked(round_no) or boat.charter(round_no),
        "paused_agents": sorted(clock.paused_agents()),
        # doc 34, O11: hours left in each work block (work_service keeps them in world_state)
        "working": {
            slug: block["left"] + 1
            for slug, block in json.loads(world_state.get("work_blocks") or "{}").items()
        },  # fmt: skip
        "agents": [b.model_dump() for b in bodies.all_bodies()],
    }
    shut = frozenset(closures.closed_now(round_no))
    states = _place_states(maps, round_no, weather, shut)
    data["place_states"] = states  # doc 35: sent every time, so the viewer sees changes live
    if include_map:
        data["map"] = {"grid": list(maps.grid()), "key": maps.current_map(),
                       "walkable": maps.walkable()}  # fmt: skip
        data["places"] = [
            {"key": p.key, "name": p.name, "kind": p.kind, "x": p.x, "y": p.y, "w": p.w,
             "h": p.h, "door": p.door, "indoor": p.indoor, **states[p.key]}
            for p in maps.places()
        ]  # fmt: skip
    return data


def _place_states(maps: Any, round_no: int, weather: str, shut: frozenset[str]) -> dict:
    """Each place's live state: open, condition and its state word, fire and overgrowth (the
    last two are filled by doc 35's fire and overgrowth steps)."""
    fires = json.loads(world_state.get("fires") or "{}")
    overgrown = json.loads(world_state.get("overgrowth") or "{}").get("places", {})
    found = {}
    for p in maps.places():
        value = conditions.get(p.key)
        found[p.key] = {
            "open": maps.closed_reason(p.key, round_no, weather, shut) is None,
            "condition": value,
            "state": conditions.state(value),
            "fire": int(fires.get(p.key, 0)),
            "overgrowth": int(overgrown.get(p.key, 0)),
        }
    return found
