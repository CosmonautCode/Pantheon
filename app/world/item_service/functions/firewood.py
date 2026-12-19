"""Keeping warm in winter (plan 39, feature 10). A house with someone in it, and a public room with
people in it, burn a log every ``FIREWOOD["burn"]`` hours: their own first, then one bought from the
village pile. Wood comes from the Orchard, the Park and the Grove, from the farm's winter shifts and
from public works. In autumn the Clerk counts what is stored.
"""

from __future__ import annotations

from pydantic_ai import RunContext

from app import defaults
from app.foundation.common_service import agents, village_time
from app.foundation.common_service.models.tools import REGULAR_ONLY, Refused, ToolDef, TurnRun
from app.foundation.database_service.models import Body
from app.foundation.database_service.repositories import bodies, events, items, world_state
from app.foundation.database_service.repositories import jobs as register
from app.world.economy_service import get_economy_manager
from app.world.item_service.functions import catalogue, inventory
from app.world.map_service import get_map_manager
from app.world.village_service import get_village_manager

__all__ = ["COLD_SEASON", "TOOLS", "cut", "flags", "gather_firewood", "on_round", "stores", "todo"]

COLD_SEASON = "cold_season"  # autumn and winter: the flag that offers the tool
WOOD = "firewood"
_MEALS = 3  # a villager eats this many things a day


def _burn_own(people: list[Body]) -> bool:
    for body in people:
        for held_in in ("home", "hand"):
            log = items.take_one(body.slug, WOOD, held_in)
            if log is not None:
                items.move(log, None, "gone")
                return True
    return False


def _buy(payers: list[str]) -> bool:
    """A log from the pile, paid by the first who can. The Treasury is always an answer for a
    public room (it is last in ``payers``)."""
    price, village = int(defaults.FIREWOOD["price"]), get_village_manager()
    if not village.wood_pile():
        return False
    economy = get_economy_manager()
    for payer in payers:
        body = bodies.get(payer)
        has = economy.treasury() if payer == "treasury" else body.credits if body else 0
        if has >= price:
            if payer != "treasury":  # the Treasury's own wood
                economy.pay(payer, "treasury", price, "Firewood")
            return village.take_wood()
    return False


def _heat(round_no: int) -> None:
    village = get_village_manager()
    inside: dict[str, list[Body]] = {}
    for body in bodies.living():
        inside.setdefault(body.place, []).append(body)
    for key, people in sorted(inside.items()):
        place = get_map_manager().place(key)
        if place is None or not place.indoor or village.warm(key, round_no):
            continue
        if key.startswith("home_"):
            mine = [b for b in people if b.home_place == key] or people
            lit = _burn_own(mine) or _buy([b.slug for b in mine])
        else:
            keeper = register.keeper_of(key)
            lit = _buy([keeper, "treasury"] if keeper else ["treasury"])
        if lit:
            village.feed_fire(key, round_no)


def cut(slug: str, count: int, round_no: int, *, paid: bool) -> str:
    """Wood for the village pile from a winter shift. ``paid``: the Treasury buys it, at half of
    what it sells for; public works are on a wage already."""
    taken = get_village_manager().add_wood(count)
    pay = taken * int(defaults.FIREWOOD["price"]) // 2
    if paid and 0 < pay <= get_economy_manager().treasury():
        get_economy_manager().pay("treasury", slug, pay, "Firewood for the village")
        return f" Nothing grows now, so you cut {taken} logs for the village pile (€{pay})."
    if not taken:
        return " The village woodpile is full."
    return f" You cut {taken} logs for the village pile."


async def gather_firewood(ctx: RunContext[TurnRun]) -> str:
    """Gather firewood here: your house burns it in winter (about two logs a day)."""
    run = ctx.deps
    found = inventory.grant(run.slug, WOOD, int(defaults.FIREWOOD["gather"]))
    if not found:
        raise Refused("Your hands are full.")
    bodies.add_stats(run.slug, energy=-3)
    first = agents.name_of(run.slug).split()[0]
    events.record(run, "gathered_wood", f"{first} gathered {found} logs.")
    return f"You gather {found} logs. Store them at home, or keep them on you."


def stores() -> dict[str, int]:
    """Days of food and of firewood the village has, if nothing more came in."""
    living = max(1, len(bodies.living()))
    food = sum(n for k, n in get_village_manager().market_stock().items() if _edible(k))
    wood = get_village_manager().wood_pile()
    for body in bodies.living():
        for held_in in ("hand", "home", "shop"):
            held = inventory.carried(body.slug, held_in)
            food += sum(n for k, n in held.items() if _edible(k))
            wood += held.get(WOOD, 0)
    homes = len({b.home_place for b in bodies.living()})
    a_day = max(1, round(homes * 24 / int(defaults.FIREWOOD["burn"])))
    return {"food": food // (_MEALS * living), "wood": wood // a_day}


def _edible(kind: str) -> bool:
    found = catalogue.get(kind)
    return bool(found and (found.eat.get("fullness") or kind == "flour"))


def _count(round_no: int) -> None:
    """The Clerk's warning: at the middle of autumn, on its last day, and in mid-winter."""
    maps = get_map_manager()
    if village_time.hour_of(round_no) != 8:
        return
    left = maps.days_to_winter(round_no)
    middle = maps.half_way(round_no) and (left is not None or maps.is_winter(round_no))
    if left != 1 and not middle:
        return
    found = stores()
    when = f"Winter comes in {left} day{'s' if left != 1 else ''}. " if left else ""
    events.append(round_no, "stores_counted", actor="clerk", place="town_hall",
                  text=f"The Clerk counts the stores. {when}There is food for {found['food']} days "
                  f"and firewood for {found['wood']} days. A house burns two logs a day in "
                  "winter.", data={"reach": "village", **found})  # fmt: skip


def on_round(round_no: int) -> None:
    if get_map_manager().is_winter(round_no):
        _heat(round_no)
    _count(round_no)


def flags(_run: TurnRun) -> set[str]:
    now, maps = world_state.get_int("round", 0), get_map_manager()
    return {COLD_SEASON} if maps.is_winter(now) or maps.days_to_winter(now) else set()


def todo(slug: str, round_no: int) -> list[str]:
    """One line in autumn and winter for someone whose house has no wood."""
    maps, body = get_map_manager(), bodies.get(slug)
    left, winter = maps.days_to_winter(round_no), maps.is_winter(round_no)
    if body is None or not (left or winter):
        return []
    wood = items.count(slug, WOOD, "home") + items.count(slug, WOOD)
    if wood >= 4:
        return []
    when = "It is winter" if winter else f"Winter comes in {left} days"
    return [f"{when} and you have {wood} logs (your house burns 2 a day): gather_firewood at the "
            "Orchard, the Park or the Grove, or it buys from the village pile."]  # fmt: skip


TOOLS = (
    ToolDef(gather_firewood, tier="place", places=frozenset({"farm", "park", "olive_grove"}),
            minutes=30, kinds=REGULAR_ONLY, needs=frozenset({COLD_SEASON})),
)  # fmt: skip
