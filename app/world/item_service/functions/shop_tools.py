"""The shopkeeper's price tool (plan 14 E10): set what your own shop charges. A rise of more
than half in one go makes the paper."""

from __future__ import annotations

from pydantic_ai import RunContext

from app import defaults
from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import custom_items, events, items, world_state
from app.world.economy_service import get_economy_manager
from app.world.item_service.functions import catalogue, inventory
from app.world.village_service import get_village_manager

__all__ = ["TOOLS", "base_price", "seed_shelves", "set_price", "stock_shelf"]

_SHOPS = frozenset({"cafe", "market", "tavern", "black_market"})
_CAFE = {"meal": "meal", "drink": "drink", "a meal": "meal", "a drink": "drink"}


def base_price(place: str, item: str) -> tuple[str, int]:
    """``(item key, usual price)`` for what ``place`` sells, or refuse."""
    economy, village = get_economy_manager(), get_village_manager()
    if place == "cafe" and item.strip().lower() in _CAFE:
        key = _CAFE[item.strip().lower()]
        base = economy.rules()["meal"] if key == "meal" else 1
        return key, village.price(key, base)
    if place == "tavern":  # doc 35: a meal or a drink
        key = _CAFE.get(item.strip().lower(), "drink")
        return key, village.price("meal", economy.rules()["meal"]) if key == "meal" else 3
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
        price: The new price in euros.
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
    events.record(run, kind, f"{name} set the price of {key} to €{new} (was €{old}).", data=data)
    return f"{key} now costs €{new} here (usual €{base})."


async def stock_shelf(ctx: RunContext[TurnRun], item: str, count: int = 1) -> str:
    """Put food you carry on your own shop's shelf (the Cafe cooks meals from its shelf).

    Args:
        item: What to stock: bread, vegetables, fish, apple, flour, soup or stew.
        count: How many (1 to 15).
    """
    run = ctx.deps
    if get_economy_manager().shop_owner(run.place) != run.slug:
        raise Refused("You can only stock your own shop.")
    found = catalogue.get(item)
    if found is None:
        raise Refused(f"There is no {item} on the island.")
    items.move(inventory.take(run.slug, found.kind), run.slug, "shop")
    put = 1
    while put < min(int(count), 15) and items.count(run.slug, found.kind):
        items.move(inventory.take(run.slug, found.kind), run.slug, "shop")
        put += 1
    left = len(items.held(run.slug, "shop"))
    back = get_economy_manager().refund(run.slug, put * round(found.price))
    paid = f" The till pays you €{back} for it." if back else ""
    return f"{put} {found.kind} put on your shelf. {left} things on the shelf now.{paid}"


TOOLS = (
    ToolDef(set_price, tier="place", places=_SHOPS, minutes=2),
    ToolDef(stock_shelf, tier="place", places=_SHOPS, minutes=2, needs=frozenset({"shopkeeper"})),
)


def seed_shelves() -> None:
    """Once per world: the Kettle opens well stocked (plan 15), so the first days do not go
    hungry while the farmer and fishers start selling."""
    version = str(defaults.STOCK_TOPUP + 1)  # "2" was the first top-up; each raise tops up again
    if world_state.get("shelves_seeded") == version:
        return
    cook = get_economy_manager().shop_owner("cafe")
    if cook:
        have = {
            k: sum(1 for i in items.held(cook, "shop") if i["kind"] == k)
            for k, _ in defaults.KETTLE_STOCK
        }
        for kind, count in defaults.KETTLE_STOCK:
            for _ in range(max(0, count - have[kind])):
                items.add(kind, cook, held_in="shop")
    _seed_tavern()
    _top_up_market()
    world_state.set_value("shelves_seeded", version)


def _seed_tavern() -> None:
    """Doc 35: the Anchor's keeper opens with a little food on the shelf (none in older saves,
    whose ``TAVERN_STOCK`` is pinned empty)."""
    keeper = get_economy_manager().shop_owner("tavern")
    if not keeper:
        return
    for kind, count in defaults.TAVERN_STOCK:
        have = sum(1 for i in items.held(keeper, "shop") if i["kind"] == kind)
        for _ in range(max(0, count - have)):
            items.add(kind, keeper, held_in="shop")


def _top_up_market() -> None:
    """The Market trader's stall is topped up to the starting stock, once per top-up."""
    village = get_village_manager()
    stock = village.market_stock()
    village.set_market_stock(
        {**stock, **{k: max(n, stock.get(k, 0)) for k, n in defaults.MARKET_STOCK.items()}}
    )
