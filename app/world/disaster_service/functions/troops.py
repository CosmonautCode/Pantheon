"""Soldiers from the Mainland (doc 35 section 2c, Q2c-1): four soldiers with rifles who follow
the governor's orders (the ruler's, in a dictatorship) for 48 hours.

Unless ordered otherwise they spread out, one at each of the busiest places. Orders: spread out,
patrol a place, guard a place, arrest a villager, enforce the curfew, clear a place of zombies,
or shoot a villager. Whatever the order, a soldier shoots at a zombie where it stands. A shot does
40 damage to a villager (3 kill a healthy one) and counts as one of a zombie's 3 hits. Shooting a
villager is never quiet: the whole village hears it, it names the governor who gave the order, and
everyone who saw it trusts the governor much less.A shot from range carries no risk of a bite.

State: ``world_state["troop_orders"]`` {order, target, by}.
"""

from __future__ import annotations

import json
from collections import Counter

from pydantic_ai import RunContext

from app.foundation.common_service import agents, village_time
from app.foundation.common_service.models.tools import Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import bodies, events, town, world_state
from app.mind.relationship_service import get_relationship_manager
from app.world.disaster_service.functions import outbreak, visitors
from app.world.map_service import get_map_manager
from app.world.needs_service import get_needs_manager

__all__ = ["ORDERS", "SHOT", "TOOLS", "act", "flags", "on_round", "order_troops", "orders"]

ORDERS = ("spread", "patrol", "guard", "arrest", "enforce_curfew", "clear", "shoot")
SHOT, SHOT_TRUST = 40, -45
_BUSY = ("square", "market", "town_hall", "port")  # when nobody is about


def orders() -> dict:
    return json.loads(world_state.get("troop_orders") or '{"order": "spread", "target": ""}')


def _soldiers() -> list[dict]:
    return [v for v in visitors.all_() if v["role"] == "soldier"]


async def order_troops(ctx: RunContext[TurnRun], order: str, target: str) -> str:
    """As governor: order the Mainland's soldiers. spread (target: "all": one at each of the
    busiest places), patrol (a place), guard (a place), arrest (a villager),
    enforce_curfew (target: "night"), clear (a place: shoot the zombies there), or shoot (a
    villager: they will shoot to kill, and everyone will know you ordered it).

    Args:
        order: spread, patrol, guard, arrest, enforce_curfew, clear or shoot.
        target: The place or the villager.
    """
    run = ctx.deps
    order = order.strip().lower().replace(" ", "_")
    if town.holder("mayor") != run.slug:
        raise Refused("The soldiers take orders only from the governor.")
    if not _soldiers():
        raise Refused("There are no soldiers on the island.")
    if order not in ORDERS:
        raise Refused(f"Orders: {', '.join(ORDERS)}.")
    maps = get_map_manager()
    if order in ("arrest", "shoot"):
        slug = agents.slug_for(target)
        if slug is None or slug == run.slug:
            raise Refused(f"There is nobody called {target}.")
        found = slug
    elif order in ("enforce_curfew", "spread"):
        found = "night" if order == "enforce_curfew" else ""
    else:
        found = maps.resolve(target)
        if found is None:
            raise Refused(f"There is no place called {target}.")
    world_state.set_value("troop_orders", json.dumps({"order": order, "target": found,
                                                     "by": run.slug}))  # fmt: skip
    events.record(run, "troops_ordered", f"Governor {agents.name_of(run.slug)} ordered the "
                  f"soldiers: {order.replace('_', ' ')} {target}.",
                  data={"reach": "village", "public_record": True})  # fmt: skip
    if order in ("spread", "patrol", "guard"):  # they walk there now; the rest is for the hour
        people = visitors.all_()
        act([v for v in people if v["role"] == "soldier"], run.round)
        visitors.save(people)
    return f"The soldiers salute: {order.replace('_', ' ')} {target}."


def _move(group: list[dict], place: str) -> None:
    for v in group:
        v["place"] = place


def _detain(slug: str, round_no: int, why: str) -> None:
    cell = get_map_manager().or_fallback("watch_house")
    bodies.update(slug, status="detained", status_until=round_no + 12, place=cell)
    events.append(round_no, "detained", actor="soldiers", target=slug, place=cell,
                  text=f"Soldiers took {agents.name_of(slug)} to {cell.replace('_', ' ')}: "
                  f"{why}.", data={"reach": "village", "public_record": True})  # fmt: skip


def _shoot(group: list[dict], target: str, by: str | None, round_no: int) -> bool:
    """Every soldier fires once at ``target``. True when the target is down."""
    body = bodies.get(target)
    if body is None or body.is_dead:
        return True
    _move(group, body.place)
    if target in outbreak.zombies():
        return any(outbreak.shoot(target, "soldiers", round_no) for _ in group)
    bodies.add_stats(target, health=-SHOT * len(group))
    governor = agents.name_of(by) if by else "the governor"
    events.append(round_no, "shot", actor="soldiers", target=target, place=body.place,
                  text=f"Soldiers shot {body.name}, on the orders of {governor}.",
                  data={"reach": "village", "public_record": True, "ordered_by": by})  # fmt: skip
    if by:
        rel = get_relationship_manager()
        for seen in bodies.at_place(body.place):
            if seen.slug not in (by, target) and seen.slug in agents.slugs():
                with agents.use(seen.slug):
                    rel.apply(by, SHOT_TRUST, SHOT_TRUST, kind="regime",
                              reason="had a villager shot", round_no=round_no)  # fmt: skip
    return get_needs_manager().die_if_spent(target, round_no, "shot by soldiers")


def _spread(group: list[dict]) -> None:
    """One soldier at each of the busiest places (not at homes)."""
    maps = get_map_manager()
    about = Counter(b.place for b in bodies.all_bodies() if b.status in ("awake", "zombie")
                    and not b.place.startswith("home_"))  # fmt: skip
    places = [p for p, _ in about.most_common(len(group))]
    places += [p for p in _BUSY if p not in places and maps.exists(p)]
    for n, v in enumerate(group):
        v["place"] = places[n % len(places)]


def _defend(group: list[dict], round_no: int) -> None:
    """Each soldier fires once at a zombie standing where they stand."""
    for v in group:
        here = [b.slug for b in bodies.at_place(v["place"]) if b.slug in outbreak.zombies()]
        if here:
            outbreak.shoot(here[0], "soldiers", round_no)


def act(group: list[dict], round_no: int) -> None:
    """One round of the soldiers, by their standing order."""
    found = orders()
    order, target, by = found["order"], found["target"], found.get("by")
    done = json.dumps({"order": "spread", "target": ""})
    if order in ("patrol", "guard", "clear"):
        _move(group, target)
    elif order == "arrest":
        body = bodies.get(target)
        if body and not body.is_dead and body.status != "detained":
            _move(group, body.place)
            if get_map_manager().boarded(body.place):
                return  # boarded in: they wait at the door
            _detain(target, round_no, "by the governor's order")
        world_state.set_value("troop_orders", done)
    elif order == "enforce_curfew" and village_time.is_night(round_no):
        out = [b for b in bodies.all_bodies() if b.status == "awake" and not b.is_dead
               and b.place != b.home_place and b.slug != by][: len(group)]  # fmt: skip
        for v, body in zip(group, out, strict=False):
            v["place"] = body.place
            _detain(body.slug, round_no, "out after dark")
    elif order == "shoot":
        if _shoot(group, target, by, round_no):
            world_state.set_value("troop_orders", done)
    else:
        _spread(group)
    _defend(group, round_no)


def on_round(round_no: int) -> None:
    people = visitors.all_()
    group = [v for v in people if v["role"] == "soldier"]
    if group:
        act(group, round_no)
        visitors.save(people)

def flags(run: TurnRun) -> set[str]:
    return {"commands_troops"} if _soldiers() and town.holder("mayor") == run.slug else set()


TOOLS = (
    ToolDef(order_troops, tier="situational", needs=frozenset({"commands_troops"}), minutes=5),
)
