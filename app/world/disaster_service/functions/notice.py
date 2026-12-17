"""Who knows about a fire (doc 35). A villager at a burning building, or at one within 2 tiles,
sees it at once (the ``fire_near`` flag and a to-do line). The whole village hears the alarm
once: at once by day or when someone awake is there, and at night in an empty building only
when the fire reaches 40 ("smoke over the Library")."""

from __future__ import annotations

import json

from app.foundation.common_service import village_time
from app.foundation.common_service.models.tools import TurnRun
from app.foundation.database_service.repositories import bodies, events, items, world_state
from app.world.disaster_service.functions import fire
from app.world.map_service import get_map_manager

__all__ = ["NIGHT_ALARM", "flags", "on_round", "todo"]

NIGHT_ALARM = 40


def _alarmed() -> set[str]:
    return set(json.loads(world_state.get("fire_alarms") or "[]"))


def _witnessed(place: str) -> bool:
    return any(b.status == "awake" for p in [place, *fire.neighbours(place)]
               for b in bodies.at_place(p))  # fmt: skip


def on_round(round_no: int) -> None:
    """Raise the village alarm for each fire not yet known, and forget fires that are out."""
    found, burning = _alarmed(), fire.burning()
    for place, amount in burning.items():
        if place in found:
            continue
        night = village_time.is_night(round_no)
        if night and amount < NIGHT_ALARM and not _witnessed(place):
            continue
        name = get_map_manager().place(place).name
        sight = "Smoke rises over" if night else "Flames are coming from"
        events.append(round_no, "fire_alarm", actor="fire", place=place,
                      text=f"{sight} {name}! Bring buckets of water.",
                      data={"reach": "village", "level": amount})  # fmt: skip
        found.add(place)
    world_state.set_value("fire_alarms", json.dumps(sorted(found & set(burning))))


def flags(run: TurnRun) -> set[str]:
    found = {"fire_near"} if fire.near(run.place) else set()
    if items.count(run.slug, "lighter"):
        found.add("has_lighter")  # set_fire is offered only to someone holding a lighter
    return found


def todo(slug: str) -> list[str]:
    body = bodies.get(slug)
    if body is None or body.status != "awake":
        return []
    maps, lines = get_map_manager(), []
    for place in fire.near(body.place):
        amount, name = fire.level(place), maps.place(place).name
        here = "You are at" if place == body.place else "Close by is"
        heat = " The heat is dangerous: keep back unless dousing it." if amount >= 40 else ""
        lines.append(f"{here} a fire: {name} is burning (fire {amount}/100). Fetch water in a "
                     f"bucket and douse it, or it will burn down.{heat}")  # fmt: skip
    return lines
