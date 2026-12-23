"""Buy orders (doc 34, O13): a shop owner asks to buy goods at a price. The money is held from
its cash when the order is posted, so an order is always paid. Anyone holding the goods sells
to it at the shop or at the Market; the goods go onto the buyer's shelf (the Market trader's:
onto the stall). Producers see the open orders in their to-do, with a hint to hire a hand (O8).
"""

from __future__ import annotations

import json

from pydantic_ai import RunContext

from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import events as log
from app.foundation.database_service.repositories import items, world_state
from app.foundation.database_service.repositories import jobs as register
from app.world.economy_service import get_economy_manager
from app.world.item_service.functions import catalogue
from app.world.village_service import get_village_manager

__all__ = ["TOOLS", "cancel_buy_order", "open_orders", "post_buy_order", "sell_to_order", "todo"]

_SHOPS = frozenset({"cafe", "market", "tavern", "workshop", "press"})
_PRODUCERS = ("farm", "port", "olive_grove")  # their keepers sell what they make
MAX_OPEN = 4


def _load() -> list[dict]:
    return json.loads(world_state.get("buy_orders") or "[]")


def _save(found: list[dict]) -> None:
    world_state.set_value("buy_orders", json.dumps(found))


def open_orders() -> list[dict]:
    return [o for o in _load() if o["left"] > 0]


def _line(o: dict) -> str:
    who, place = agents.name_of(o["buyer"]).split()[0], o["place"].replace("_", " ")
    return (f"#{o['id']} {who} buys {o['left']} {o['item']} at €{o['price']} each (at the "
            f"{place} or the Market)")  # fmt: skip


async def post_buy_order(ctx: RunContext[TurnRun], item: str, price: int, count: int) -> str:
    """As a shop owner at your shop: offer to buy goods. The money is held now and paid to
    whoever sells to the order.

    Args:
        item: What you want, e.g. "vegetables".
        price: Euros for each one.
        count: How many (1 to 20).
    """
    run = ctx.deps
    if get_economy_manager().shop_owner(run.place) != run.slug or run.place not in _SHOPS:
        raise Refused("Post a buy order at your own shop.")
    found = catalogue.get(item)
    if found is None or not 1 <= count <= 20 or price < 1:
        raise Refused("Name an item, a price of at least €1 and a count from 1 to 20.")
    mine = [o for o in open_orders() if o["buyer"] == run.slug]
    if len(mine) >= MAX_OPEN:
        raise Refused(f"You have {MAX_OPEN} open buy orders. Cancel one first.")
    total = price * count
    economy = get_economy_manager()
    payer = economy.payer(run.slug)
    if economy.means(payer) < total:
        raise Refused(f"You need €{total} to hold for this order.")
    economy.hold(payer, total, "A buy order")
    orders = _load()
    order = {"id": max((o["id"] for o in orders), default=0) + 1, "buyer": run.slug,
             "item": found.kind, "price": price, "left": count, "place": run.place,
             "round": run.round}  # fmt: skip
    _save([*orders, order])
    text = f"{agents.name_of(run.slug).split()[0]} wants to buy {count} {found.kind} at €{price}."
    log.record(run, "buy_order", text, data={"reach": "village", "order": order["id"]})
    return f"Buy order #{order['id']} is open. €{total} is held for it."


async def sell_to_order(ctx: RunContext[TurnRun], order_id: int, count: int = 1) -> str:
    """Sell goods you carry to an open buy order, at the buyer's shop or at the Market.

    Args:
        order_id: The order's number.
        count: How many to sell.
    """
    run = ctx.deps
    orders = _load()
    order = next((o for o in orders if o["id"] == order_id and o["left"] > 0), None)
    if order is None:
        raise Refused(f"There is no open buy order #{order_id}.")
    if run.place not in (order["place"], "market"):
        raise Refused(f"Sell to order #{order_id} at the {order['place']} or the Market.")
    if order["buyer"] == run.slug:
        raise Refused("That is your own order.")
    sold = 0
    for _ in range(max(1, min(count, order["left"]))):
        item_id = items.take_one(run.slug, order["item"], "hand")
        if item_id is None:
            break
        if order["place"] == "market":
            items.move(item_id, None, "gone")
            get_village_manager().add_to_market(order["item"])
        else:
            items.move(item_id, order["buyer"], "shop")
        sold += 1
    if not sold:
        raise Refused(f"You carry no {order['item']}.")
    order["left"] -= sold
    _save(orders)
    paid = sold * order["price"]
    get_economy_manager().earn(run.slug, paid)
    log.record(run, "sold", f"{agents.name_of(run.slug).split()[0]} sold {sold} {order['item']} "
               f"to {agents.name_of(order['buyer']).split()[0]}'s buy order.",
               target=order["buyer"], data={"order": order_id})  # fmt: skip
    return f"You sold {sold} {order['item']} for €{paid}."


async def cancel_buy_order(ctx: RunContext[TurnRun], order_id: int) -> str:
    """Cancel one of your buy orders; the money still held comes back to you.

    Args:
        order_id: The order's number.
    """
    run = ctx.deps
    orders = _load()
    order = next((o for o in orders if o["id"] == order_id and o["buyer"] == run.slug), None)
    if order is None or order["left"] <= 0:
        raise Refused(f"You have no open buy order #{order_id}.")
    back = order["left"] * order["price"]
    order["left"] = 0
    _save(orders)
    economy = get_economy_manager()
    economy.release(economy.payer(run.slug), back)
    return f"Order #{order_id} is cancelled. €{back} comes back to you."


def todo(slug: str) -> list[str]:
    """The orders a villager could fill with what it carries, and for a producer whose goods
    are wanted, a hint to hire a hand (O8)."""
    found = open_orders()
    if not found:
        return []
    carried = {i["kind"] for i in items.held(slug, "hand")}
    lines = [f"Buy order {_line(o)}: sell_to_order." for o in found
             if o["item"] in carried and o["buyer"] != slug][:3]  # fmt: skip
    if slug in {register.keeper_of(place) for place in _PRODUCERS}:
        wanted = sum(o["left"] for o in found)
        lines.append(f"Goods are in demand: {wanted} wanted by buy orders. To make more, hire a "
                     "hand (hire) from the villagers with no paid work.")  # fmt: skip
    return lines


TOOLS = (
    ToolDef(post_buy_order, tier="place", places=_SHOPS, minutes=5),
    ToolDef(sell_to_order, tier="place", places=frozenset({"market", *_SHOPS}), minutes=5),
    ToolDef(cancel_buy_order, tier="place", places=_SHOPS, minutes=2),
)
