"""The whole village in one dictionary, for the Viewer and the API."""

from __future__ import annotations

import json
from typing import Any

from app.foundation.common_service import village_time
from app.foundation.database_service.repositories import bodies, world_state
from app.world.map_service import get_map_manager
from app.world.village_service.functions import boat, clock, closures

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
    if include_map:
        data["map"] = {"grid": list(maps.grid()), "key": maps.current_map(),
                       "walkable": maps.walkable()}  # fmt: skip
        data["places"] = [
            {
                "key": p.key,
                "name": p.name,
                "kind": p.kind,
                "x": p.x,
                "y": p.y,
                "w": p.w,
                "h": p.h,
                "door": p.door,
                "indoor": p.indoor,
                "open": maps.closed_reason(p.key, round_no, weather, shut) is None,
            }  # fmt: skip
            for p in maps.places()
        ]
    return data
