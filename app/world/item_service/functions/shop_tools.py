"""The shopkeeper's price tool (plan 14 E10): set what your own shop charges. A rise of more
than half in one go makes the paper."""

from __future__ import annotations

from pydantic_ai import RunContext

from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import custom_items, events
from app.world.economy_service import get_economy_manager
from app.world.item_service.functions import catalogue
from app.world.village_service import get_village_manager

__all__ = ["TOOLS", "base_price", "set_price"]

_SHOPS = frozenset({"cafe", "market", "tavern", "black_market"})
_CAFE = {"meal": "meal", "drink": "drink", "a meal": "meal", "a drink": "drink"}


def base_price(place: str, item: str) -> tuple[str, int]:
    """``(item key, usual price)`` for what ``place`` sells, or refuse."""
    economy, village = get_economy_manager(), get_village_manager()
    if place == "cafe" and item.strip().lower() in _CAFE:
        key = _CAFE[item.strip().lower()]
        base = economy.rules()["meal"] if key == "meal" else 1
        return key, village.price(key, base)
    if place == "tavern":
        return "drink", 3
    found = catalogue.get(item)
    if found is None:
        raise Refused(f"There is no {item} on the island.")
    if place == "black_market":
        own = custom_items.get(found.kind)
        if own is None or own["boat"]:
            raise Refused(f"The back alley does not deal in {found.kind}.")
        return found.kind, round(own["price"] * 1.5)
    return found.kind, village.price(found.kind, found.price)


async def set_price(ctx: RunContext[TurnRun], item: str, price: int) -> str:
    """Set the price of something your own shop sells (half to three times the usual price).

    Args:
        item: What (a meal or drink at the Cafe; a drink at the Tavern; a stall item).
        price: The new price in pounds.
    """
    run = ctx.deps
    economy = get_economy_manager()
    if economy.shop_owner(run.place) != run.slug:
        raise Refused("You can only set prices at your own shop.")
    key, base = base_price(run.place, item)
    old, new = economy.set_shop_price(run.place, key, int(price), base)
    hike = new > old * 1.5
    name = agents.name_of(run.slug).split()[0]
    data = {"item": key, "old": old, "new": new} | ({"reach": "village"} if hike else {})
    kind = "price_hike" if hike else "price_set"
    events.record(run, kind, f"{name} set the price of {key} to £{new} (was £{old}).", data=data)
    return f"{key} now costs £{new} here (usual £{base})."


TOOLS = (ToolDef(set_price, tier="place", places=_SHOPS, minutes=2),)
