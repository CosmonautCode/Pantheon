"""Fighting a fire, and starting one (doc 35, section 3).

``fetch_water`` fills a bucket at any building, the Square's well or the Harbour. Every building
keeps one spare bucket, so a villager with none can still take one. ``douse_fire`` throws it on
a fire here or within 2 tiles: the fire drops by 10 (12 for a villager in good health, 15 near
the Fire Station). A fire found at 40 needs about 10 buckets from one villager over two hours.
``set_fire`` needs a lighter: it is arson, a crime, and anyone here sees it.

``fetch_water`` and ``douse_fire`` are offered only near a fire (the ``fire_near`` flag).
"""

from __future__ import annotations

import json

from pydantic_ai import RunContext

from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import bodies, events, items, world_state
from app.world.disaster_service.functions import fire
from app.world.map_service import get_map_manager

__all__ = ["DOUSE", "TOOLS", "douse_fire", "fetch_water", "set_fire", "water_at"]

DOUSE, STRONG, STATION = 10, 12, 15
_WELLS = frozenset({"square", "port"})  # the Square's well and the sea at the Harbour
_STATION_REACH = 8


def water_at(place: str) -> bool:
    found = get_map_manager().place(place)
    return bool(found and (found.indoor or place in _WELLS))


def _first(slug: str) -> str:
    return agents.name_of(slug).split()[0]


def _take_spare(place: str) -> bool:
    """Take the building's spare bucket (one each, the Fire Station six). True if there was one."""
    found = json.loads(world_state.get("spare_buckets") or "{}")
    left = found.get(place, 6 if place == "fire_station" else 1)
    if left <= 0:
        return False
    found[place] = left - 1
    world_state.set_value("spare_buckets", json.dumps(found))
    return True


async def fetch_water(ctx: RunContext[TurnRun]) -> str:
    """Fill a bucket with water here (any building, the Square's well or the Harbour), to throw
    on a fire. Uses your own empty bucket, or the building's spare one."""
    run = ctx.deps
    if not water_at(run.place):
        raise Refused("There is no water here. Any building, the Square's well or the Harbour "
                      "has water.")  # fmt: skip
    empty = items.take_one(run.slug, "bucket")
    if empty is not None:
        items.move(empty, None, "gone")
    elif not _take_spare(run.place):
        raise Refused("You have no bucket, and the spare one here is gone. Buy one at the "
                      "Market or find another building.")  # fmt: skip
    items.add("bucket_of_water", run.slug)
    events.record(run, "fetched_water", f"{_first(run.slug)} filled a bucket with water.")
    return "You fill a bucket with water. Carry it to the fire and douse it."


def _strength(run: TurnRun, place: str) -> int:
    station = get_map_manager().place("fire_station")
    if station is not None and place in fire.neighbours("fire_station", _STATION_REACH):
        return STATION
    me = bodies.get(run.slug)
    return STRONG if me and me.health >= 80 else DOUSE


async def douse_fire(ctx: RunContext[TurnRun], place: str = "") -> str:
    """Throw a bucket of water on a fire here or close by. Each bucket brings the fire down;
    a big fire needs many buckets and many hands.

    Args:
        place: Which burning building (optional when only one is near).
    """
    run = ctx.deps
    near = fire.near(run.place)
    if not near:
        raise Refused("There is no fire here or close by.")
    target = get_map_manager().resolve(place) if place.strip() else near[0]
    if target not in near:
        raise Refused(f"That is not burning near you. Burning near you: {', '.join(near)}.")
    water = items.take_one(run.slug, "bucket_of_water")
    if water is None:
        raise Refused("You need a bucket of water. Fetch water first (fetch_water).")
    items.move(water, None, "gone")
    items.add("bucket", run.slug)  # the bucket is empty again
    left = fire.douse(target, _strength(run, target))
    name = get_map_manager().place(target).name
    events.record(run, "doused", f"{_first(run.slug)} threw water on the fire at {name}.",
                  place=target, data={"left": left})  # fmt: skip
    if left <= 0:
        fire.stop(target, run.round, f"put out by {_first(run.slug)} and the bucket line",
                  actor=run.slug)  # fmt: skip
        return f"The last flames hiss out. The fire at {name} is out!"
    return f"The water hits the flames. The fire at {name} is down to {left}/100."


async def set_fire(ctx: RunContext[TurnRun]) -> str:
    """Set fire to the building you are at with a lighter. This is arson: a serious crime, and
    anyone here sees you do it."""
    run = ctx.deps
    if items.take_one(run.slug, "lighter") is None:
        raise Refused("You need a lighter.")
    if not fire.can_burn(run.place):
        raise Refused("Nothing here will catch.")
    if fire.level(run.place):
        raise Refused("It is already burning.")
    fire.start(run.place, 15, run.round, "arson", actor=run.slug)
    name = get_map_manager().place(run.place).name
    events.record(run, "arson", f"{_first(run.slug)} set fire to {name}.",
                  data={"crime": "arson"})  # fmt: skip
    return f"The flame catches. {name.capitalize()} is burning."


TOOLS = (
    ToolDef(fetch_water, tier="situational", needs=frozenset({"fire_near"}), minutes=5),
    ToolDef(douse_fire, tier="situational", needs=frozenset({"fire_near"}), minutes=10),
    ToolDef(set_fire, tier="situational", needs=frozenset({"has_lighter"}), minutes=5),
)
