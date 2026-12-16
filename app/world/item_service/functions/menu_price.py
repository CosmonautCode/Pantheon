"""A kitchen's meal price follows what it is cooked from (doc 34, O10): the average price of
the food on the cook's shelf plus a margin of €1.50, at least €2. Worked out each hour for the
Kettle (``world_state["meal_cost"]``) and, since doc 35, the Anchor (``"meal_cost_tavern"``).
A price the cook sets herself (set_price) still wins."""

from __future__ import annotations

from app.foundation.database_service.repositories import items, world_state
from app.world.economy_service import get_economy_manager
from app.world.item_service.functions import catalogue

__all__ = ["KITCHENS", "MARGIN", "update", "update_place"]

MARGIN = 1.5
KITCHENS = {"cafe": "meal_cost", "tavern": "meal_cost_tavern"}  # place: where its cost is kept
_FOOD = ("stew", "soup", "bread", "vegetables", "fish", "apple", "flour")


def update_place(place: str) -> int | None:
    owner = get_economy_manager().shop_owner(place)
    shelf = [i["kind"] for i in items.held(owner, "shop") if i["kind"] in _FOOD] if owner else []
    if not shelf:
        world_state.set_value(KITCHENS[place], 0)  # 0: the money rules' meal price
        return None
    cost = sum(catalogue.get(k).price for k in shelf) / len(shelf)
    price = max(2, int(cost + MARGIN + 0.5))
    world_state.set_value(KITCHENS[place], price)
    return price


def update() -> int | None:
    """Both kitchens. Returns the Kettle's price."""
    update_place("tavern")
    return update_place("cafe")
