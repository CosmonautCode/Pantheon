"""The Market as a place to trade (plan 15). The trader's stall sells its stock; any villager
may list their own goods at their own price (paying the trader a stall fee). A buyer pays the
seller of the cheapest offer. Selling to the stall means the trader buys with his own cash.
"""

from __future__ import annotations

import json

from pydantic_ai import RunContext

from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import bodies, events, items, world_state
from app.world.economy_service import get_economy_manager
from app.world.item_service.functions import catalogue, inventory, tools_places
from app.world.village_service import get_village_manager

__all__ = ["TOOLS", "buy_item", "check_prices", "list_for_sale", "listings", "sell_item", "unlist"]

_MARKET = frozenset({"market"})


def listings() -> list[dict]:
    return json.loads(world_state.get("listings") or "[]")


def _save(found: list[dict]) -> None:
    world_state.set_value("listings", json.dumps(found))


def _trader() -> str | None:
    return get_economy_manager().shop_owner("market")


def _first(slug: str) -> str:
    return agents.name_of(slug).split()[0]


def _offers(kind: str, me) -> list[tuple[int, str, dict | None]]:
    """``(price, seller, listing)`` for ``kind``: the stall's offer and every listing."""
    found = [(x["price"], x["seller"], x) for x in listings() if x["kind"] == kind]
    trader, item = _trader(), catalogue.get(kind)
    if trader and item and get_village_manager().market_stock().get(kind, 0) > 0:
        found.append((tools_places.stall_price(item, me, False), trader, None))
    return sorted(found, key=lambda o: o[0])


async def check_prices(ctx: RunContext[TurnRun]) -> str:
    """What is for sale at the Market, from whom, and for how much."""
    me = bodies.get(ctx.deps.slug)
    lines = []
    trader = _trader()
    for kind, count in sorted(get_village_manager().market_stock().items()):
        item = catalogue.get(kind)
        if item and count:
            buy, sell = (tools_places.stall_price(item, me, s) for s in (False, True))
            lines.append(
                f"- {kind}: €{buy} at {_first(trader) if trader else 'the'} stall "
                f"({count} left; the stall buys at €{sell})"
            )
    for x in listings():
        lines.append(f"- {x['kind']}: €{x['price']} from {_first(x['seller'])} (listing)")
    return "\n".join(lines) or "Nothing is for sale. Farmers, fishers and makers sell here."


async def buy_item(ctx: RunContext[TurnRun], item: str) -> str:
    """Buy the cheapest offer of something at the Market. You pay the seller.

    Args:
        item: What to buy (check_prices lists the offers).
    """
    run, me = ctx.deps, bodies.get(ctx.deps.slug)
    found = catalogue.get(item)
    offers = [o for o in _offers(found.kind, me) if o[1] != run.slug] if found else []
    if not offers:
        raise Refused(f"Nobody is selling {item} here now. Use check_prices.")
    price, seller, listing = offers[0]
    economy = get_economy_manager()
    economy.sale(run.slug, seller, price, f"A {found.kind}")
    if listing is None:
        get_village_manager().take_from_market(found.kind)
        inventory.grant(run.slug, found.kind)
    else:
        _save([x for x in listings() if x["id"] != listing["id"]])
        items.move(listing["item_id"], run.slug, "hand")
    events.record(
        run,
        "bought",
        f"{me.first_name} bought a {found.kind} from {_first(seller)} at the Market.",
        target=seller,
        data={"price": price},
    )
    return f"You bought a {found.kind} from {_first(seller)} for €{price}."


async def sell_item(ctx: RunContext[TurnRun], item: str) -> str:
    """Sell something you carry to the Market trader's stall, for the trader's cash.

    Args:
        item: What to sell.
    """
    run, me = ctx.deps, bodies.get(ctx.deps.slug)
    found, trader = catalogue.get(item), _trader()
    if found is None or trader is None:
        raise Refused(f"Nobody here buys {item}.")
    item_id = inventory.take(run.slug, found.kind)
    if trader != run.slug:
        price = tools_places.stall_price(found, me, True)
        try:
            get_economy_manager().sale(trader, run.slug, price, f"A {found.kind}")
        except Refused as err:
            items.move(item_id, run.slug, "hand")
            raise Refused(f"{_first(trader)} cannot afford it. List it yourself.") from err
    items.move(item_id, None, "gone")
    get_village_manager().add_to_market(found.kind)
    events.record(run, "sold", f"{me.first_name} sold a {found.kind} to the stall.")
    return f"Sold to the stall. You have €{bodies.get(run.slug).credits}."


async def list_for_sale(ctx: RunContext[TurnRun], item: str, price: int) -> str:
    """Put something you carry on sale at the Market at your price (a small stall fee; none with
    Trading skill).

    Args:
        item: What to sell.
        price: Your price in euros.
    """
    run = ctx.deps
    found, trader = catalogue.get(item), _trader()
    if found is None or price < 1:
        raise Refused("Name a real item and a price of at least €1.")
    fee = int(get_economy_manager().rules()["stall_fee"])
    skilled = bodies.get(run.slug).skill("trading") >= 1  # doc 36
    if trader and trader != run.slug and fee and not skilled:
        get_economy_manager().sale(run.slug, trader, fee, "The stall fee")
    item_id = inventory.take(run.slug, found.kind)
    items.move(item_id, run.slug, "listed")
    found_list = listings()
    found_list.append(
        {
            "id": max([x["id"] for x in found_list] or [0]) + 1,
            "seller": run.slug,
            "kind": found.kind,
            "price": int(price),
            "item_id": item_id,
        }
    )
    _save(found_list)
    events.record(
        run,
        "listed",
        f"{_first(run.slug)} put {found.kind} on sale at €{price}.",
        data={"reach": "village"},
    )
    return f"Your {found.kind} is on sale at €{price}. You are paid when someone buys it."


async def unlist(ctx: RunContext[TurnRun], item: str) -> str:
    """Take your own listed goods back off sale.

    Args:
        item: What to take back.
    """
    run, found = ctx.deps, catalogue.get(item)
    mine = [x for x in listings() if x["seller"] == run.slug and found and x["kind"] == found.kind]
    if not mine:
        raise Refused(f"You have no {item} on sale.")
    items.move(mine[0]["item_id"], run.slug, "hand")
    _save([x for x in listings() if x["id"] != mine[0]["id"]])
    return f"You take your {found.kind} back."


TOOLS = (
    ToolDef(check_prices, tier="place", places=_MARKET, minutes=1),
    ToolDef(buy_item, tier="place", places=_MARKET, minutes=5),
    ToolDef(sell_item, tier="place", places=_MARKET, minutes=5),
    ToolDef(list_for_sale, tier="place", places=_MARKET, minutes=5),
    ToolDef(unlist, tier="place", places=_MARKET, minutes=2),
)
