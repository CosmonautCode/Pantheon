"""The soldiers hunt a villager (``order_troops`` arrest or shoot, doc 35 section 2c). They do not
know where the villager is. They split up, the villager's home first and then the nearest places,
and walk from one to the next. The soldier who finds the villager acts at once: takes them to the
cell, or fires, one shot a step, until the villager is down. Nobody can get into a boarded-up
home: a soldier waits at its door.

This runs in real time with the helicopters (``flights.tick``), and stands still with the world
when it is paused.

State: ``searched`` and ``known`` (the first shot was heard) in ``world_state["troop_orders"]``,
and ``walk`` (steps still to walk) on each soldier.
"""

from __future__ import annotations

import json

from app.foundation.common_service import agents
from app.foundation.database_service.repositories import bodies, events, world_state
from app.mind.relationship_service import get_relationship_manager
from app.world.disaster_service.functions import outbreak, troops, visitors
from app.world.map_service import get_map_manager
from app.world.needs_service import get_needs_manager

__all__ = ["SHOT", "step"]

SHOT, SHOT_TRUST = 40, -45  # 3 shots kill a healthy villager


def _next(soldier: dict, group: list[dict], searched: list[str], home: str) -> str | None:
    """The villager's home first, then the nearest place where no soldier looks or has looked."""
    taken = {v["place"] for v in group} | set(searched)
    left = [p.key for p in get_map_manager().places() if p.key not in taken]
    if home in left:
        return home
    return min(left, key=lambda p: visitors.walk_ticks(soldier["place"], p), default=None)


def _fire(target: str, by: str | None, round_no: int, first: bool) -> bool:
    """One soldier fires once. True when the target is down. The whole village hears of the first
    shot, and those who see it trust the governor much less."""
    if target in outbreak.zombies():
        return outbreak.shoot(target, "soldiers", round_no)
    body = bodies.get(target)
    bodies.add_stats(target, health=-SHOT)
    governor = agents.name_of(by) if by else "the governor"
    data = {"public_record": True, "ordered_by": by} | ({"reach": "village"} if first else {})
    events.append(round_no, "shot", actor="soldiers", target=target, place=body.place,
                  text=f"A soldier shot {body.name}, on the orders of {governor}.",
                  data=data)  # fmt: skip
    if by and first:
        rel = get_relationship_manager()
        for seen in bodies.at_place(body.place):
            if seen.slug not in (by, target) and seen.slug in agents.slugs():
                with agents.use(seen.slug):
                    rel.apply(by, SHOT_TRUST, SHOT_TRUST, kind="regime",
                              reason="had a villager shot", round_no=round_no)  # fmt: skip
    return get_needs_manager().die_if_spent(target, round_no, "shot by soldiers")


def step(group: list[dict], round_no: int) -> bool:
    """One step of the hunt for a crew of soldiers. True when one of them acted."""
    found = troops.orders()
    if found["order"] not in ("arrest", "shoot"):
        return False
    arrest = found["order"] == "arrest"
    body = bodies.get(found["target"])
    if body is None or body.is_dead or (arrest and body.status == "detained"):
        troops.stand_down()
        return False
    searched, fired = found.setdefault("searched", []), False
    for v in group:
        if v.get("walk", 0) > 0:
            v["walk"] -= 1
            continue
        fired = troops.defend([v], round_no) or fired
        if body.place == v["place"] and body.status != "away":
            if fired or get_map_manager().boarded(body.place):
                continue  # one shot at a time; or they wait at the door
            if arrest:
                troops.detain(body.slug, round_no, "by the governor's order")
                v["place"] = bodies.get(body.slug).place  # the one who found them goes along
                troops.stand_down()
                return True
            fired = True
            if _fire(body.slug, found.get("by"), round_no, not found.get("known")):
                troops.stand_down()
                return True
            found["known"] = True
            continue
        if v["place"] not in searched:
            searched.append(v["place"])
        place = _next(v, group, searched, body.home_place)
        if place is None:
            searched.clear()  # they have looked everywhere: they start again
            continue
        v["walk"], v["place"] = visitors.walk_ticks(v["place"], place), place
    world_state.set_value("troop_orders", json.dumps(found))
    return fired
