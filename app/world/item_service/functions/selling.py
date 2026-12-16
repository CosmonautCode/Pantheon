"""Prompts that keep goods moving (closed economy): a producer holding goods is told where to
sell them, the Kettle's cook is told when the shelf runs low, and a shopkeeper with no
customers for hours is told to advertise."""

from __future__ import annotations

from collections import Counter

from app import defaults
from app.foundation.common_service import village_time
from app.foundation.database_service.repositories import events, items
from app.world.economy_service import get_economy_manager
from app.world.item_service.functions import boat_trade

__all__ = ["todo"]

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


def _kettle_line(slug: str) -> str | None:
    if get_economy_manager().shop_owner("cafe") != slug:
        return None
    shelf = len(items.held(slug, "shop"))
    if shelf >= defaults.KETTLE_LOW:
        return None
    return (
        f"The Kettle's shelf is low ({shelf} items): each meal uses one. Post a buy order here "
        "(post_buy_order: the farmer and the fisherwoman sell to it), buy at the Market or "
        "off the boat, then stock_shelf; or cook soup and stew from vegetables and fish."
    )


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
    lines = (_kettle_line(slug), _goods_line(slug), _quiet_line(slug, round_no))
    return [line for line in lines if line]
