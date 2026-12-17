"""Prompts that keep goods moving (closed economy): a producer holding goods is told where to
sell them, the keepers of the Kettle and the Anchor are told when the shelf
runs low, and a shopkeeper with no customers for hours is told to advertise."""

from __future__ import annotations

from collections import Counter

from app import defaults
from app.foundation.common_service import village_time
from app.foundation.database_service.repositories import events, items
from app.world.economy_service import get_economy_manager
from app.world.item_service.functions import bar, boat_trade, food_sources
from app.world.village_service import get_village_manager

__all__ = ["shelf_todo", "todo"]

_KEEP = {"backpack", "golf_club", "m-9_pistol", "medicine", "revolver", "toolkit"}  # tools


def _goods_line(slug: str) -> str | None:
    held = Counter(i["kind"] for i in items.held(slug) if i["kind"] not in _KEEP)
    many = {k: n for k, n in held.items() if n >= defaults.SELL_HINT_AT}
    if not many:
        return None
    listed = ", ".join(f"{n} {k.replace('_', ' ')}" for k, n in sorted(many.items()))
    boat = [k for k in many if k in boat_trade.EXPORTS]
    to_boat = f"; the boat buys {', '.join(boat)} from 06:00 to 09:00" if boat else ""
    return (
        f"Goods to sell: you hold {listed}. Sell them: list_for_sale at the Market at your "
        f"price, sell_item to the stall, or offer them to the Kettle's cook{to_boat}."
    )


def shelf_todo(slug: str) -> list[str]:
    """For the keeper of the Kettle or the Anchor: fill the shelf, and what the Market has for it
    now. It comes early in the to-do, for a village with an empty kitchen goes hungry."""
    economy = get_economy_manager()
    place = next((p for p in food_sources.KITCHENS if economy.shop_owner(p) == slug), None)
    if place is None:
        return []
    lines, meals = [], food_sources.kitchen_food(place)
    low = defaults.KETTLE_LOW if place == "cafe" else defaults.KETTLE_LOW // 2
    if meals < low:
        name = food_sources.KITCHENS[place].replace("the", "The", 1)
        stock = food_sources.stall_text(slug)
        flour = get_village_manager().market_stock().get("flour", 0)
        stock += f"{', ' if stock else ''}flour ({flour} left)" if flour else ""
        has = f" The Market stall has {stock} now." if stock else ""
        lines.append(
            f"{name}'s shelf is low ({meals} meals left) and people are hungry. Restock it "
            f"today:{has} Go there, buy_item several at a time (count), come back and stock_shelf "
            "with the same count. Cooking first makes more meals: bread from flour, soup from "
            "vegetables, stew from fish and vegetables. Or post_buy_order here for the farmer "
            "and the fisherwoman."
        )
    if place == "tavern" and bar.count() < 5:
        lines.append(f"The bar has {bar.count()} drinks left: a shift here (work) puts more out.")
    return lines


_SHOP_NAMES = {"cafe": "the Kettle", "tavern": "the Anchor", "black_market": "the Black Market",
               "market": "your stall", "press": "the Press"}  # fmt: skip
_SALES = ("ate", "drank", "bought", "contraband", "treated")


def _quiet_line(slug: str, round_no: int) -> str | None:
    """A shopkeeper with no customers for hours is told to bring some in."""
    economy = get_economy_manager()
    shop = next((s for s in _SHOP_NAMES if economy.shop_owner(s) == slug), None)
    if shop is None or not 10 <= village_time.hour_of(round_no) < 21:
        return None
    since = round_no - defaults.QUIET_SHOP_HOURS
    sold = any(e["place"] == shop and e["round"] > since and e["actor"] != slug
               for e in events.latest(400) if e["kind"] in _SALES)  # fmt: skip
    if sold:
        return None
    return (
        f"Trade is slow at {_SHOP_NAMES[shop]}: nobody has bought anything for "
        f"{defaults.QUIET_SHOP_HOURS} hours. Bring customers in: post_offer on the Square "
        "board, try a lower price (set_price), or tell people what you have."
    )


def todo(slug: str, round_no: int) -> list[str]:
    lines = (_goods_line(slug), _quiet_line(slug, round_no))
    return [line for line in lines if line]
