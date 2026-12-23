"""Trade with Altis, the island's only door (plan 15). The boat sells imports (money
leaves the island) and buys exports (money comes in); customs on both go to the Treasury.
While it is in, the Market trader may buy its cargo wholesale for his stall; he chooses what
and how much."""

from __future__ import annotations

import json

from pydantic_ai import RunContext

from app.foundation.common_service import agents, village_time
from app.foundation.common_service.models.tools import Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import (
    bodies,
    custom_items,
    events,
    items,
    metric_flows,
    world_state,
)
from app.world.economy_service import get_economy_manager
from app.world.item_service.functions import catalogue, inventory, quality
from app.world.neighbour_service import get_neighbour_manager
from app.world.village_service import get_village_manager

__all__ = [
    "EXPORTS",
    "TOOLS",
    "WHOLESALE",
    "buy_from_boat",
    "buy_wholesale",
    "sell_to_boat",
    "trader_todo",
    "wholesale_price",
]

EXPORTS = (
    "fish",
    "apple",
    "vegetables",
    "flour",
    "bread",
    "painting",
    "chair",
    "lantern",
    "toolkit",
    "gift_box",
    "flowers",
)
WHOLESALE, EXPORT_SHARE, MASTER_SHARE = 0.7, 0.8, 0.9  # of the island price (Trading 3)
_PORT = frozenset({"port"})


def _base(kind: str) -> int:
    item = catalogue.get(kind)
    return get_village_manager().price(kind, item.price if item else 1)


def _docked() -> None:
    if not get_village_manager().boat_docked():
        raise Refused("The boat is not in. It docks at 06:00 most mornings and leaves at 09:00.")


def _asked(kind: str, share: float = 1.0) -> int:
    """What the boat asks now: the island price, and what the other island adds or takes off."""
    village = get_village_manager()
    food = catalogue.is_food(kind)  # a good harvest in Altis makes food cheaper
    factor = get_neighbour_manager().import_factor(village.current_round(), food)
    return max(1, round(_base(kind) * share * factor))


def wholesale_price(kind: str) -> int:
    return _asked(kind, WHOLESALE)


async def buy_wholesale(ctx: RunContext[TurnRun], item: str, count: int) -> str:
    """As the Market trader: buy goods off the boat at the wholesale price (70% of the usual
    price, plus import duty) to sell on your stall. Buy what is in demand.

    Args:
        item: What to buy from the boat's cargo.
        count: How many (1 to 20).
    """
    run = ctx.deps
    _docked()
    village, economy = get_village_manager(), get_economy_manager()
    if economy.shop_owner("market") != run.slug:
        raise Refused("Only the Market trader buys wholesale. Use buy_from_boat.")
    found = catalogue.get(item)
    have = village.boat_cargo().get(found.kind, 0) if found else 0
    if not have:
        listed = ", ".join(f"{n} {k}" for k, n in village.boat_cargo().items() if n) or "nothing"
        raise Refused(f"The boat's cargo: {listed}.")
    bought, spent = 0, 0
    for _ in range(min(max(1, count), have, 20)):
        try:
            spent += economy.import_purchase(
                economy.payer(run.slug), wholesale_price(found.kind), run.round,
                f"Wholesale {found.kind}",
            )
        except Refused:
            break
        village.take_boat_cargo(found.kind)
        village.add_to_market(found.kind)
        bought += 1
    if not bought:
        raise Refused(f"You cannot afford a {found.kind} at €{wholesale_price(found.kind)}.")
    metric_flows.add(run.round, food_brought=bought if catalogue.is_food(found.kind) else 0)
    events.record(
        run,
        "wholesale",
        f"{agents.name_of(run.slug)} bought {bought} {found.kind} off the boat for the Market.",
        data={"reach": "village"},
    )
    return f"You bought {bought} {found.kind} for €{spent} (duty included). They are on your stall."


def trader_todo(slug: str, round_no: int) -> list[str]:
    """The trader, while the boat is in: its cargo and prices, and what his stall lacks."""
    village, economy = get_village_manager(), get_economy_manager()
    if economy.shop_owner("market") != slug or not village.boat_docked():
        return []
    cargo = (
        ", ".join(f"{n} {k} at €{wholesale_price(k)}" for k, n in village.boat_cargo().items() if n)
        or "nothing left"
    )
    stall = village.market_stock()
    low = [k for k, n in stall.items() if n <= 2] or ["nothing"]
    return [
        f"THE BOAT IS IN until 09:00. Wholesale cargo: {cargo}. Your stall is low on or out "
        f"of: {', '.join(low)}. Go to the Harbour and buy_wholesale what will sell; keep "
        "enough cash for your upkeep."
    ]


async def buy_from_boat(ctx: RunContext[TurnRun], item: str) -> str:
    """Buy an import from the boat while it is docked (06:00 to 09:00). The price goes to the
    Altis and customs duty to the Treasury.

    Args:
        item: What to buy (what is left of its cargo, or the trader's special goods).
    """
    run = ctx.deps
    _docked()
    found = catalogue.get(item)
    village = get_village_manager()
    specials = {i["kind"] for i in custom_items.all_items() if i["boat"]}
    if found is None or (
        village.boat_cargo().get(found.kind, 0) <= 0 and found.kind not in specials
    ):
        left = [k for k, n in village.boat_cargo().items() if n] + sorted(specials)
        raise Refused(f"The boat has for sale: {', '.join(left) or 'nothing left'}.")
    paid = get_economy_manager().import_purchase(
        run.slug, _asked(found.kind), run.round, f"A {found.kind}"
    )
    if found.kind not in specials:
        village.take_boat_cargo(found.kind)
    inventory.grant(run.slug, found.kind)
    metric_flows.add(run.round, food_bought=int(catalogue.is_food(found.kind)))
    events.record(
        run, "bought", f"{agents.name_of(run.slug).split()[0]} bought a {found.kind} off the boat."
    )
    return f"You bought a {found.kind} for €{paid}, customs included."


def _sold_today(round_no: int) -> int:
    return json.loads(world_state.get("boat_bought") or "{}").get(
        str(village_time.day_of(round_no)), 0
    )


async def sell_to_boat(ctx: RunContext[TurnRun], item: str) -> str:
    """Sell your goods to the boat for Altis (fish, produce, crafts, paintings). Money
    comes into the island; export duty goes to the Treasury.

    Args:
        item: What to sell.
    """
    run = ctx.deps
    _docked()
    found = catalogue.get(item)
    if found is None or found.kind not in EXPORTS:
        raise Refused(f"The boat buys: {', '.join(EXPORTS)}.")
    cap = int(get_economy_manager().rules()["boat_buys"])
    if _sold_today(run.round) >= cap:
        raise Refused(f"The boat has bought all it will today ({cap} items).")
    item_id = inventory.take(run.slug, found.kind)
    made = (items.get(item_id) or {}).get("quality")
    items.move(item_id, None, "gone")
    master = bodies.get(run.slug).skill("trading") >= 3
    share = quality.factor(made) * (MASTER_SHARE if master else EXPORT_SHARE)
    share *= get_neighbour_manager().export_factor(run.round)
    kept = get_economy_manager().export_sale(
        run.slug, max(1, round(_base(found.kind) * share)), run.round, f"A {found.kind}"
    )
    day = str(village_time.day_of(run.round))
    counts = json.loads(world_state.get("boat_bought") or "{}")
    counts[day] = counts.get(day, 0) + 1
    world_state.set_value("boat_bought", json.dumps({day: counts[day]}))
    events.record(
        run, "exported", f"{agents.name_of(run.slug).split()[0]} sold a {found.kind} to the boat."
    )
    return f"Sold to Altis. You keep €{kept} after export duty."


TOOLS = (
    ToolDef(buy_wholesale, tier="place", places=_PORT, minutes=10),
    ToolDef(buy_from_boat, tier="place", places=_PORT, minutes=5),
    ToolDef(sell_to_boat, tier="place", places=_PORT, minutes=5, needs=frozenset({"boat_in"})),
)
