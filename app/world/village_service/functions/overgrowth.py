"""Overgrowth (doc 35 section 6). Places and roads that nobody uses grow over, 0 to 100.

Each hour a place with nobody in it for 2 days grows by 1 (3 times as fast with fewer than 5
villagers alive); a place in use is slowly cleared (-2 an hour). A road tile follows the place
nearest to it, so the roads of a busy quarter stay clear. Above 60 a place loses a point of
condition an hour; above 80 not even the wear floor protects it. ``clear_weeds`` cuts it back.
Older saves have ``OVERGROWTH`` off.

State: ``world_state["overgrowth"]`` {places: {key: level}, roads: {"x,y": level},
visited: {key: round}}.
"""

from __future__ import annotations

import json

from app import defaults
from app.foundation.database_service.repositories import bodies, world_state
from app.world.map_service import get_map_manager
from app.world.village_service.functions import conditions

__all__ = ["FAST_BELOW", "NEGLECT", "clear", "level", "on_hour", "roads", "state"]

NEGLECT, FAST_BELOW = 48, 5  # hours before a place starts to grow; few villagers: faster
_ROAD = frozenset(".P")


def state() -> dict:
    found = json.loads(world_state.get("overgrowth") or "{}")
    return {"places": found.get("places", {}), "roads": found.get("roads", {}),
            "visited": found.get("visited", {})}  # fmt: skip


def _save(found: dict) -> None:
    world_state.set_value("overgrowth", json.dumps(found))


def level(place: str) -> int:
    return int(state()["places"].get(place, 0))


def roads() -> dict[str, int]:
    return {k: v for k, v in state()["roads"].items() if v > 0}


def _nearest(places: list, x: int, y: int) -> str:
    return min(places, key=lambda p: (p.door[0] - x) ** 2 + (p.door[1] - y) ** 2).key


def on_hour(round_no: int) -> None:
    if not defaults.OVERGROWTH:
        return
    maps, found = get_map_manager(), state()
    living = [
        b for b in bodies.all_bodies() if not b.is_dead and b.status not in ("away", "zombie")
    ]
    rate = 3 if len(living) < FAST_BELOW else 1
    for body in living:
        found["visited"][body.place] = round_no
    places = [p for p in maps.places() if not p.key.startswith("site_")]
    for p in places:
        seen = found["visited"].setdefault(p.key, round_no)
        now = int(found["places"].get(p.key, 0))
        now = max(0, now - 2) if round_no - seen < NEGLECT else min(100, now + rate)
        found["places"][p.key] = now
        if now > 60:
            conditions.change(p.key, -1, floor=0 if now > 80 else int(defaults.WEAR_FLOOR))
    grid = maps.grid()
    if places and round_no % 6 == 0:  # roads follow their nearest place, worked out 4 a day
        by_place = found["places"]
        cells = [(x, y) for y, row in enumerate(grid) for x, ch in enumerate(row) if ch in _ROAD]
        near = {(x, y): by_place.get(_nearest(places, x, y), 0) for x, y in cells}
        found["roads"] = {f"{x},{y}": v for (x, y), v in near.items() if v > 0}
    _save(found)


def clear(place: str, amount: int, round_no: int) -> int:
    found = state()
    found["places"][place] = max(0, int(found["places"].get(place, 0)) - amount)
    found["visited"][place] = round_no
    _save(found)
    return found["places"][place]
