"""A shopkeeper at their own shop eats from their own stock for free: the trader from the stall,
the keepers of the Kettle and the Anchor from the kitchen shelf."""

from __future__ import annotations

from collections import Counter

from app.foundation.database_service.repositories import items
from app.world.economy_service import get_economy_manager
from app.world.item_service.functions import catalogue
from app.world.village_service import get_village_manager

__all__ = ["best_food", "foods", "use"]


def foods(slug: str, place: str) -> dict[str, int]:
    """The food of ``slug``'s own shop, when ``place`` is that shop."""
    if get_economy_manager().shop_owner(place) != slug:
        return {}
    if place == "market":
        stock = get_village_manager().market_stock()
    else:
        stock = Counter(i["kind"] for i in items.held(slug, "shop"))
    return {k: n for k, n in stock.items() if n > 0 and catalogue.is_food(k)}


def best_food(slug: str, place: str) -> catalogue.Item | None:
    found = [catalogue.get(k) for k in foods(slug, place)]
    return max(found, key=lambda i: i.eat.get("fullness", 0), default=None)


def use(slug: str, place: str, kind: str) -> bool:
    """Take one off the shelf or the stall. False when there is none."""
    if not foods(slug, place).get(kind):
        return False
    if place == "market":
        return get_village_manager().take_from_market(kind)
    item_id = items.take_one(slug, kind, "shop")
    if item_id is None:
        return False
    items.move(item_id, None, "gone")
    return True
