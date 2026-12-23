"""Item tools tied to places: the Market, the Workshop, the Farm, the Park and the
Harbour (the pier and the supply boat)."""

from __future__ import annotations

from pydantic_ai import RunContext

from app import defaults
from app.foundation.common_service import seeded
from app.foundation.common_service.models.tools import REGULAR_ONLY, Refused, ToolDef, TurnRun
from app.foundation.database_service.models import Body
from app.foundation.database_service.repositories import (
    bodies,
    events,
    items,
    metric_flows,
    town,
    world_state,
)
from app.mind.relationship_service import get_relationship_manager
from app.world.economy_service import get_economy_manager
from app.world.item_service.functions import catalogue, inventory, quality
from app.world.map_service import get_map_manager
from app.world.village_service import get_village_manager

__all__ = [
    "TOOLS", "craft", "fish", "harvest", "list_recipes", "pick_flowers", "stall_price",
    "watch_the_sea",
]  # fmt: skip


def _place(*keys: str) -> frozenset[str]:
    return frozenset(keys)


def _me(run: TurnRun) -> Body:
    body = bodies.get(run.slug)
    if body is None:
        raise Refused("You are not in the world.")
    return body


def _lean(slug: str) -> float:
    """How the trader leans toward a buyer, by what they know of them. Never so far that goods
    could be sold straight back at a profit."""
    trader = get_economy_manager().shop_owner("market")
    if trader is None or trader == slug:
        return 0.0
    return get_relationship_manager().repute_tilt(trader, slug)


def stall_price(item: catalogue.Item, body: Body, selling: bool) -> int:
    """The stall price: the Overseer's price, half again when the stall is nearly empty
    (selling to the stall pays less than buying). Trading 2 takes €1 off what you buy.
    It adds nothing to what you sell, or goods could be sold straight back at a profit."""
    trade = body.skill("trading")
    village = get_village_manager()
    base = get_economy_manager().shop_price(
        "market", item.kind, village.price(item.kind, item.price)
    )
    if not selling and village.scarce(item.kind):
        base = round(base * 1.5)
    elif not selling and village.plentiful(item.kind):
        base = max(1, round(base * 0.75))
    if not selling and village.calendar_active("Market day", village.current_round()):
        base = max(1, round(base * 0.8))
    if selling:
        return max(1, base - 1)
    base = max(1, base - 1, round(base * (1 - _lean(body.slug))))  # plan 39
    caps = [int(law["data"]["amount"]) for law in town.laws_of("price_cap")
            if law["data"].get("item") == item.kind]  # fmt: skip
    return min([max(1, base - (1 if trade >= 2 else 0)), *caps])  # doc 34: a price cap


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
    made = quality.of_maker(run.slug)
    inventory.grant(run.slug, kind, made=made)
    name = quality.label(kind, made)
    events.record(run, "crafted", f"{me.first_name} made a {name} at the Workshop.",
                  data={"quality": made})  # fmt: skip
    return f"You made a {name}."


async def harvest(ctx: RunContext[TurnRun]) -> str:
    """Pick fruit at the Orchard: apples to eat or sell (more with Farming skill)."""
    run, me = ctx.deps, _me(ctx.deps)
    if get_map_manager().is_winter(run.round):
        raise Refused("The trees are bare: there is nothing to pick until spring.")
    share = get_map_manager().season_yield("farm", run.round)
    ripe = max(1, round((defaults.HARVEST_BASE + me.skill("farming")) * share))
    made = inventory.grant(run.slug, "apple", ripe)
    metric_flows.add(run.round, food_produced=made)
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
    """Try your luck fishing off the pier (you catch one about two times in three)."""
    run, me = ctx.deps, _me(ctx.deps)
    seed = world_state.get_int("seed", 7)
    chance = defaults.FISH_CHANCE * get_map_manager().season_yield("port", run.round)
    if not seeded.chance(seed, run.round, chance, "fish", run.slug, run.calls_left):
        events.record(run, "fished", f"{me.first_name} fished and caught nothing.")
        return "Nothing bites."
    made = inventory.grant(run.slug, "fish")
    metric_flows.add(run.round, food_produced=made)
    events.record(run, "fished", f"{me.first_name} caught a fish.")
    return "You catch a fish!"


async def watch_the_sea(ctx: RunContext[TurnRun]) -> str:
    """Sit at the end of the pier and watch the sea for a while."""
    body = bodies.add_stats(ctx.deps.slug, mood=5, energy=1)
    events.record(ctx.deps, "watched_sea", f"{body.first_name} sat watching the sea.")
    return f"The waves come and go. Mood {body.mood}."


TOOLS = (
    ToolDef(list_recipes, tier="place", places=_place("workshop"), minutes=0),
    ToolDef(craft, tier="place", places=_place("workshop"), minutes=30, kinds=REGULAR_ONLY),
    ToolDef(harvest, tier="place", places=_place("farm"), minutes=30, kinds=REGULAR_ONLY),
    ToolDef(pick_flowers, tier="place", places=_place("park"), minutes=10),
    ToolDef(fish, tier="place", places=_place("port"), minutes=30, kinds=REGULAR_ONLY),
    ToolDef(watch_the_sea, tier="place", places=_place("port"), minutes=20),
)
