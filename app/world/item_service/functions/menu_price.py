"""The Kettle's meal price follows what it is cooked from (doc 34, O10): the average price of
the food on the cook's shelf plus a margin of €1.50, at least €2. Worked out each hour and
kept in ``world_state["meal_cost"]``; a price the cook sets herself (set_price) still wins."""

from __future__ import annotations

from app.foundation.database_service.repositories import items, world_state
from app.world.economy_service import get_economy_manager
from app.world.item_service.functions import catalogue

__all__ = ["MARGIN", "update"]

MARGIN = 1.5
_FOOD = ("stew", "soup", "bread", "vegetables", "fish", "apple", "flour")


def update() -> int | None:
    owner = get_economy_manager().shop_owner("cafe")
    shelf = [i["kind"] for i in items.held(owner, "shop") if i["kind"] in _FOOD] if owner else []
    if not shelf:
        world_state.set_value("meal_cost", 0)  # 0: the money rules' meal price
        return None
    cost = sum(catalogue.get(k).price for k in shelf) / len(shelf)
    price = max(2, int(cost + MARGIN + 0.5))
    world_state.set_value("meal_cost", price)
    return price
