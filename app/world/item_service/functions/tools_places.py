"""Item tools tied to places: the Market, the Workshop, the Farm, the Park and the
Harbour (the pier and the supply boat)."""

from __future__ import annotations

from pydantic_ai import RunContext

from app.foundation.common_service import seeded
from app.foundation.common_service.models.tools import REGULAR_ONLY, Refused, ToolDef, TurnRun
from app.foundation.database_service.models import Body
from app.foundation.database_service.repositories import (
    bodies,
    custom_items,
    events,
    items,
    world_state,
)
from app.world.economy_service import get_economy_manager
from app.world.item_service.functions import catalogue, inventory
from app.world.village_service import get_village_manager

__all__ = [
    "TOOLS", "buy_from_boat", "buy_item", "check_prices", "craft", "fish", "harvest",
    "list_recipes", "pick_flowers", "sell_item", "watch_the_sea",
]  # fmt: skip


def _place(*keys: str) -> frozenset[str]:
    return frozenset(keys)


def _me(run: TurnRun) -> Body:
    body = bodies.get(run.slug)
    if body is None:
        raise Refused("You are not in the world.")
    return body


def _price(item: catalogue.Item, body: Body, selling: bool) -> int:
    """The stall price: the Overseer's price, half again when the stall is nearly empty
    (selling to the stall pays less than buying), a little better with Trading skill."""
    trade = body.skill("trading")
    village = get_village_manager()
    base = get_economy_manager().shop_price(
        "market", item.kind, village.price(item.kind, item.price)
    )
    if not selling and village.scarce(item.kind):
        base = round(base * 1.5)
    if not selling and village.calendar_active("Market day", village.current_round()):
        base = max(1, round(base * 0.8))
    if selling:
        return max(1, base - 1 + (1 if trade >= 2 else 0))
    return max(1, base - (1 if trade >= 2 else 0))


async def check_prices(ctx: RunContext[TurnRun]) -> str:
    """What the Market stalls have on them, how many, and for how much."""
    me = _me(ctx.deps)
    lines = []
    for kind, count in sorted(get_village_manager().market_stock().items()):
        item = catalogue.get(kind)
        if item is None:
            continue
        have = f"{count} left" if count else "sold out (the boat brings more)"
        buy, sell = _price(item, me, False), _price(item, me, True)
        lines.append(f"- {kind}: buy £{buy}, sell £{sell} ({have})")
    return "\n".join(lines) or "The stalls are bare. The supply boat restocks them."


async def buy_item(ctx: RunContext[TurnRun], item: str) -> str:
    """Buy something from the Market stalls.

    Args:
        item: What to buy (check_prices lists them).
    """
    run, me = ctx.deps, _me(ctx.deps)
    found = catalogue.get(item)
    village = get_village_manager()
    if found is None or found.kind not in village.market_stock():
        raise Refused(f"The stalls do not sell {item}. Use check_prices.")
    if village.market_stock()[found.kind] <= 0:
        raise Refused(f"The {found.kind} is sold out until the supply boat comes.")
    left = get_economy_manager().spend(run.slug, _price(found, me, False), f"A {found.kind}")
    village.take_from_market(found.kind)
    inventory.grant(run.slug, found.kind)
    events.record(run, "bought", f"{me.first_name} bought a {found.kind} at the Market.")
    return f"You bought a {found.kind}. You have £{left}."


async def sell_item(ctx: RunContext[TurnRun], item: str) -> str:
    """Sell something you carry to the Market stalls.

    Args:
        item: What to sell.
    """
    run, me = ctx.deps, _me(ctx.deps)
    found = catalogue.get(item)
    if found is None:
        raise Refused(f"Nobody buys {item}.")
    items.move(inventory.take(run.slug, found.kind), None, "gone")
    get_village_manager().add_to_market(found.kind)
    total = get_economy_manager().earn(run.slug, _price(found, me, True))
    events.record(run, "sold", f"{me.first_name} sold a {found.kind} at the Market.")
    return f"Sold. You have £{total}."


async def list_recipes(ctx: RunContext[TurnRun]) -> str:
    """What can be made at the Workshop."""
    return "\n".join(
        f"- {k}: " + ", ".join(f"{n} {part}" for part, n in parts.items())
        for k, parts in catalogue.recipes().items()
    )


async def craft(ctx: RunContext[TurnRun], recipe: str) -> str:
    """Make something at the Workshop from the parts you carry.

    Args:
        recipe: What to make (list_recipes shows them).
    """
    run, me = ctx.deps, _me(ctx.deps)
    kind = catalogue.normalise(recipe)
    needs = catalogue.recipes().get(kind)
    if needs is None:
        raise Refused(f"There is no recipe for {recipe}.")
    have = inventory.carried(run.slug)
    missing = [f"{n - have[p]} {p}" for p, n in needs.items() if have[p] < n]
    if missing:
        raise Refused("You still need " + ", ".join(missing) + ".")
    for part, n in needs.items():
        for _ in range(n):
            items.move(inventory.take(run.slug, part), None, "gone")
    inventory.grant(run.slug, kind)
    events.record(run, "crafted", f"{me.first_name} made a {kind} at the Workshop.")
    return f"You made a {kind}."


async def harvest(ctx: RunContext[TurnRun]) -> str:
    """Pick fruit at the Orchard: two apples (more with Farming skill)."""
    run, me = ctx.deps, _me(ctx.deps)
    made = inventory.grant(run.slug, "apple", 2 + me.skill("farming"))
    bodies.add_stats(run.slug, energy=-3)
    events.record(run, "harvested", f"{me.first_name} picked apples at the Orchard.")
    return f"You pick {made} apples."


async def pick_flowers(ctx: RunContext[TurnRun]) -> str:
    """Pick a bunch of wild flowers in the Park (a gift for someone)."""
    run, me = ctx.deps, _me(ctx.deps)
    inventory.grant(run.slug, "flowers")
    events.record(run, "picked_flowers", f"{me.first_name} picked some flowers.")
    return "You pick a bunch of flowers."


async def fish(ctx: RunContext[TurnRun]) -> str:
    """Try your luck fishing off the pier (about half the time you catch one)."""
    run, me = ctx.deps, _me(ctx.deps)
    seed = world_state.get_int("seed", 7)
    if not seeded.chance(seed, run.round, 0.5, "fish", run.slug, run.calls_left):
        events.record(run, "fished", f"{me.first_name} fished and caught nothing.")
        return "Nothing bites."
    inventory.grant(run.slug, "fish")
    events.record(run, "fished", f"{me.first_name} caught a fish.")
    return "You catch a fish!"


_BOAT_STOCK = ("medicine", "parts", "book", "lantern", "toolkit", "tea")


async def buy_from_boat(ctx: RunContext[TurnRun], item: str) -> str:
    """Buy from the supply boat while it is docked (08:00 to 11:00): goods from the mainland.

    Args:
        item: medicine, parts, book, lantern, toolkit, tea, or anything new the trader brings.
    """
    run, me = ctx.deps, _me(ctx.deps)
    if not get_village_manager().boat_docked():
        raise Refused("The boat is not in. It docks at 08:00 most mornings.")
    found = catalogue.get(item)
    stock = _BOAT_STOCK + tuple(i["kind"] for i in custom_items.all_items() if i["boat"])
    if found is None or found.kind not in stock:
        raise Refused(f"The boat's trader sells: {', '.join(stock)}.")
    price = max(1, _price(found, me, False) - 1)
    left = get_economy_manager().spend(run.slug, price, f"A {found.kind}")
    inventory.grant(run.slug, found.kind)
    events.record(run, "bought", f"{me.first_name} bought a {found.kind} off the boat.")
    return f"You bought a {found.kind} for {price}. You have £{left}."


async def watch_the_sea(ctx: RunContext[TurnRun]) -> str:
    """Sit at the end of the pier and watch the sea for a while."""
    body = bodies.add_stats(ctx.deps.slug, mood=5, energy=1)
    events.record(ctx.deps, "watched_sea", f"{body.first_name} sat watching the sea.")
    return f"The waves come and go. Mood {body.mood}."


TOOLS = (
    ToolDef(check_prices, tier="place", places=_place("market"), minutes=1),
    ToolDef(buy_item, tier="place", places=_place("market"), minutes=5),
    ToolDef(sell_item, tier="place", places=_place("market"), minutes=5),
    ToolDef(list_recipes, tier="place", places=_place("workshop"), minutes=0),
    ToolDef(craft, tier="place", places=_place("workshop"), minutes=30, kinds=REGULAR_ONLY),
    ToolDef(harvest, tier="place", places=_place("farm"), minutes=30, kinds=REGULAR_ONLY),
    ToolDef(pick_flowers, tier="place", places=_place("park"), minutes=10),
    ToolDef(fish, tier="place", places=_place("port"), minutes=30, kinds=REGULAR_ONLY),
    ToolDef(buy_from_boat, tier="place", places=_place("port"), minutes=5),
    ToolDef(watch_the_sea, tier="place", places=_place("port"), minutes=20),
)
