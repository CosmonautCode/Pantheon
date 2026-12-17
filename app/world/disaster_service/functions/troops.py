"""Soldiers from the Mainland (doc 35 section 2c, Q2c-1): four soldiers with rifles who follow
the governor's orders (the ruler's, in a dictatorship) for 48 hours.

Unless ordered otherwise they spread out, one at each of the busiest places. Orders: spread out,
patrol a place, guard a place, arrest a villager, enforce the curfew, clear a place of zombies,
or shoot a villager. Whatever the order, soldiers fire at the zombies where they stand until the
place is clear, and they clear the place they land at before they go anywhere. A shot puts a
zombie down and carries no risk of a bite. To arrest or shoot a villager they first have to
find them (``manhunt.py``). A shooting is never quiet: the whole village hears it, it names the
governor who gave the order, and everyone who saw it trusts the governor much less.

State: ``world_state["troop_orders"]`` {order, target, by}.
"""

from __future__ import annotations

import json
from collections import Counter

from pydantic_ai import RunContext

from app.foundation.common_service import agents, village_time
from app.foundation.common_service.models.tools import Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import bodies, events, town, world_state
from app.world.disaster_service.functions import outbreak, visitors
from app.world.map_service import get_map_manager

__all__ = [
    "ORDERS", "TOOLS", "act", "defend", "detain", "flags", "land", "on_round", "order_troops",
    "orders", "stand_down",
]  # fmt: skip

ORDERS = ("spread", "patrol", "guard", "arrest", "enforce_curfew", "clear", "shoot")
_BUSY = ("square", "market", "town_hall", "port")  # when nobody is about


def orders() -> dict:
    return json.loads(world_state.get("troop_orders") or '{"order": "spread", "target": ""}')


def stand_down() -> None:
    """The order is carried out: they go back to spreading out."""
    world_state.set_value("troop_orders", json.dumps({"order": "spread", "target": ""}))


def _soldiers() -> list[dict]:
    return [v for v in visitors.all_() if v["role"] == "soldier"]


async def order_troops(ctx: RunContext[TurnRun], order: str, target: str) -> str:
    """As governor: order the Mainland's soldiers. spread (target: "all": one at each of the
    busiest places), patrol (a place), guard (a place), arrest (a villager: they split up at
    once to search for them),
    enforce_curfew (target: "night"), clear (a place: shoot the zombies there), or shoot (a
    villager: they split up at once to search for them and shoot to kill, and everyone will
    know you ordered it).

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


def detain(slug: str, round_no: int, why: str) -> None:
    cell = get_map_manager().or_fallback("watch_house")
    bodies.update(slug, status="detained", status_until=round_no + 12, place=cell)
    events.append(round_no, "detained", actor="soldiers", target=slug, place=cell,
                  text=f"Soldiers took {agents.name_of(slug)} to {cell.replace('_', ' ')}: "
                  f"{why}.", data={"reach": "village", "public_record": True})  # fmt: skip


def _spread(group: list[dict]) -> None:
    """One soldier at each of the busiest places (not at homes)."""
    maps = get_map_manager()
    about = Counter(b.place for b in bodies.all_bodies() if b.status in ("awake", "zombie")
                    and not b.place.startswith("home_"))  # fmt: skip
    places = [p for p, _ in about.most_common(len(group))]
    places += [p for p in _BUSY if p not in places and maps.exists(p)]
    for n, v in enumerate(group):
        v["place"] = places[n % len(places)]


def defend(group: list[dict], round_no: int) -> bool:
    """The soldiers fire until no zombie is left standing where they are. True when they fired."""
    fired = False
    for place in dict.fromkeys(v["place"] for v in group):
        for zombie in outbreak.zombies_at(place):
            outbreak.shoot(zombie, "soldiers", round_no)
            fired = True
    return fired


def land(group: list[dict], round_no: int) -> None:
    """Out of the helicopter: they clear the landing place, then follow their orders."""
    defend(group, round_no)
    act(group, round_no)


def act(group: list[dict], round_no: int) -> None:
    """One round of the soldiers, by their standing order."""
    found = orders()
    order, target, by = found["order"], found["target"], found.get("by")
    if order in ("patrol", "guard", "clear"):
        _move(group, target)
    elif order == "enforce_curfew" and village_time.is_night(round_no):
        out = [b for b in bodies.all_bodies() if b.status == "awake" and not b.is_dead
               and b.place != b.home_place and b.slug != by][: len(group)]  # fmt: skip
        for v, body in zip(group, out, strict=False):
            v["place"] = body.place
            detain(body.slug, round_no, "out after dark")
    elif order in ("arrest", "shoot"):
        pass  # the hunt goes on in real time (``manhunt.py``)
    else:
        _spread(group)
    defend(group, round_no)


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
