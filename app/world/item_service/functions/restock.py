"""The Market trader's standing order (doc 34, O4): when the boat docks, the stall is filled up
to its target levels from the cargo, at the wholesale price, paid from the trader's own cash.
The cheapest and lowest-stocked goods come first; it stops at a float of €10. The trader
sets the levels with ``set_restock`` and may still buy more with ``buy_wholesale``."""

from __future__ import annotations

import json

from pydantic_ai import RunContext

from app import defaults
from app.foundation.common_service import village_time
from app.foundation.common_service.models.tools import Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import bodies, events, metric_flows, world_state
from app.world.economy_service import get_economy_manager
from app.world.item_service.functions import boat_trade, catalogue
from app.world.village_service import get_village_manager

__all__ = ["FLOAT", "TOOLS", "levels", "set_restock", "standing_order"]

FLOAT = 10  # the trader keeps this much cash


def levels() -> dict[str, int]:
    return {**defaults.MARKET_STOCK, **json.loads(world_state.get("restock_levels") or "{}")}


def standing_order(round_no: int) -> dict[str, int]:
    """Once a day while the boat is in. Returns what was bought."""
    village, economy = get_village_manager(), get_economy_manager()
    day = village_time.day_of(round_no)
    trader = economy.shop_owner("market")
    body = bodies.get(trader) if trader else None
    if not village.boat_docked() or world_state.get_int("restocked_day", -1) == day:
        return {}
    world_state.set_value("restocked_day", day)
    if body is None or body.is_dead:
        return {}
    payer = economy.payer(trader)
    stock, cargo, targets = village.market_stock(), village.boat_cargo(), levels()

    def first(kind: str) -> tuple[int, float]:  # the cheapest, then the lowest-stocked
        return boat_trade.wholesale_price(kind), stock.get(kind, 0) / targets[kind]

    order = sorted((k for k in targets if cargo.get(k) and targets[k]), key=first)
    bought: dict[str, int] = {}
    for kind in order:
        price = boat_trade.wholesale_price(kind)
        while stock.get(kind, 0) < targets[kind] and village.boat_cargo().get(kind, 0) > 0:
            if economy.means(payer) - round(price * 1.1) < FLOAT:
                break
            economy.import_purchase(payer, price, round_no, f"Restock {kind}")
            village.take_boat_cargo(kind)
            village.add_to_market(kind)
            stock[kind] = stock.get(kind, 0) + 1
            bought[kind] = bought.get(kind, 0) + 1
    food = sum(n for k, n in bought.items() if catalogue.is_food(k))
    metric_flows.add(round_no, food_brought=food)
    if bought:
        listed = ", ".join(f"{n} {k}" for k, n in bought.items())
        events.append(round_no, "restocked", actor=trader, place="market",
                      text=f"{body.first_name} restocked the Market from the boat: {listed}.",
                      data={"reach": "village", "bought": bought})  # fmt: skip
    return bought


async def set_restock(ctx: RunContext[TurnRun], item: str, level: int) -> str:
    """As the Market trader: how many of an item your stall should hold. Each morning the boat
    tops the stall up to this level from your cash (0 to stop restocking it).

    Args:
        item: The item, e.g. "fish".
        level: How many to keep (0 to 30).
    """
    run = ctx.deps
    if get_economy_manager().shop_owner("market") != run.slug:
        raise Refused("Only the Market trader sets the restock levels.")
    found = catalogue.get(item)
    if found is None or not 0 <= level <= 30:
        raise Refused("Name an item and a level from 0 to 30.")
    saved = json.loads(world_state.get("restock_levels") or "{}")
    saved[found.kind] = int(level)
    world_state.set_value("restock_levels", json.dumps(saved))
    return f"The stall will be topped up to {level} {found.kind} when the boat docks."


TOOLS = (ToolDef(set_restock, tier="place", places=frozenset({"market"}), minutes=2),)
