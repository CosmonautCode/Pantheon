"""Buying at the Market: the cheapest offer, the trader's stall or a villager's listing, several
at a time. Someone starving eats what they buy at once. The trader takes goods off their own
stall for free. The hands are checked before any money moves."""

from __future__ import annotations

from pydantic_ai import RunContext

from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import bodies, events, items, metric_flows
from app.world.economy_service import get_economy_manager
from app.world.item_service.functions import catalogue, food_sources, inventory, trade
from app.world.village_service import get_village_manager

__all__ = ["FULL", "MAX_COUNT", "STARVING", "TOOLS", "buy_item"]

MAX_COUNT = 10
STARVING, FULL = 20, 60  # below the first you eat what you buy; eating stops at the second
_ANY_FOOD = {"", "food", "some food", "meal", "a meal", "hot meal", "something to eat"}


def _first(slug: str) -> str:
    return agents.name_of(slug).split()[0]


def _choose(slug: str, item: str) -> catalogue.Item:
    """The item named; for "food", the most filling food on the stall the cash pays for."""
    if item.strip().lower() in _ANY_FOOD:
        cash = bodies.get(slug).credits
        food = food_sources.stall_food(slug)
        kind = next((k for k, price, _ in food if price <= cash), food[0][0] if food else "")
        item = kind or item
    found = catalogue.get(item)
    if found is None or not trade.offers_for(found.kind, slug):
        food = food_sources.stall_text(slug)
        instead = f"The stall's food: {food}." if food else "Use check_prices."
        raise Refused(f"Nobody is selling {item or 'food'} here now. {instead}")
    return found


def _eats_now(slug: str, found: catalogue.Item, eat_now: bool | None) -> bool:
    """What the buyer asked for; else yes when starving, but a cook keeps the ingredients."""
    if not found.consumed or not catalogue.is_food(found.kind):
        return False
    if eat_now is not None:
        return eat_now
    economy = get_economy_manager()
    cook = any(economy.shop_owner(k) == slug for k in food_sources.KITCHENS)
    return not cook and bodies.get(slug).fullness < STARVING


def _take_one(slug: str, kind: str, eat: bool, why: str) -> tuple[str, int]:
    """Pay for one and eat it or put it in the hands. Returns the seller and the price."""
    offers = trade.offers_for(kind, slug)
    if not offers:
        raise Refused(f"There is no more {kind}.")
    price, seller, listing = offers[0]
    if not eat:
        inventory.check_room(slug, kind)  # before the money moves
    if seller == slug:
        price = 0  # the trader's own stall
    else:
        get_economy_manager().sale(slug, seller, price, why)
    if listing is not None:
        trade.remove_listing(listing["id"])
        items.move(listing["item_id"], None if eat else slug, "gone" if eat else "hand")
    else:
        get_village_manager().take_from_market(kind)
        if not eat:
            inventory.grant(slug, kind)
    return seller, price


async def buy_item(
    ctx: RunContext[TurnRun], item: str, count: int = 1, eat_now: bool | None = None
) -> str:
    """Buy from the Market stall (or a villager's listing, when it is cheaper). The trader need
    not be there and you need not ask anyone. Your own stall is free to you.

    Args:
        item: What to buy (check_prices lists it), or "food" for the best food you can pay for.
        count: How many (1 to 10).
        eat_now: True to eat it at once, until you are full. Left out, you do so when starving.
    """
    run, count = ctx.deps, max(1, min(int(count), MAX_COUNT))
    found = _choose(run.slug, item)
    eats = _eats_now(run.slug, found, eat_now)
    sellers: list[str] = []
    spent = eaten = 0
    stopped = ""
    for _ in range(count):
        eat = eats and (bodies.get(run.slug).fullness < FULL or not (eaten or sellers))
        try:
            seller, price = _take_one(run.slug, found.kind, eat, f"A {found.kind}")
        except Refused as err:
            if not sellers:
                raise
            stopped = f" Then it stopped: {err}"
            break
        sellers.append(seller)
        spent += price
        if eat:
            bodies.add_stats(run.slug, **found.eat)
            eaten += 1
    return _report(run, found.kind, sellers, spent, eaten) + stopped


def _report(run: TurnRun, kind: str, sellers: list[str], spent: int, eaten: int) -> str:
    me, n = bodies.get(run.slug), len(sellers)
    goods = f"{n} {kind}" if n > 1 else f"a {kind}"
    names = " and ".join(_first(s) for s in dict.fromkeys(sellers))
    data = {"price": spent, "count": n}
    if set(sellers) == {run.slug}:
        events.record(run, "took_stock", f"{me.first_name} took {goods} from the stall.", data=data)
        told = f"You take {goods} from your own stall."
    else:
        seller = next(s for s in sellers if s != run.slug)
        events.record(run, "bought", f"{me.first_name} bought {goods} from {names} at the Market.",
                      target=seller, data=data)  # fmt: skip
        told = f"You bought {goods} from {names} for €{spent}. You have €{me.credits}."
    if eaten:
        metric_flows.add(run.round, food_consumed=eaten)
        events.record(run, "ate", f"{me.first_name} ate some {kind}.")
        told += f" You eat {eaten} of them now. Fullness {me.fullness}."
        if eaten == n == 1:
            told = told.replace("1 of them", "it")
    return told


TOOLS = (ToolDef(buy_item, tier="place", places=frozenset({"market"}), minutes=5),)
