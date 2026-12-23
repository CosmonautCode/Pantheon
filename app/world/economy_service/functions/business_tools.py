"""What villagers can do with a shop: buy it, sell it, bid for one that failed (plan 39)."""

from __future__ import annotations

from pydantic_ai import RunContext

from app.foundation.common_service import agents, village_time
from app.foundation.common_service.models.tools import Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import bodies, events
from app.foundation.database_service.repositories import jobs as register
from app.world.economy_service.functions import businesses, tills
from app.world.map_service import get_map_manager

__all__ = ["TOOLS", "bid", "buy_business", "flags", "sell_business", "todo"]

_ENOUGH = 0.4  # of the price in cash: the Bank may lend the rest


def _place(text: str) -> str:
    key = get_map_manager().resolve(text)
    if key not in tills.KINDS or not tills.active():
        names = ", ".join(businesses.name_of(p) for p in tills.KINDS)
        raise Refused(f"The businesses are: {names}.")
    return key


async def buy_business(ctx: RunContext[TurnRun], business: str) -> str:
    """Buy a shop that is for sale. Its profit is then yours each day. With less cash than it costs,
    the Bank lends you up to 60% of the price for 7 days.

    Args:
        business: Which one, e.g. "the Anchor".
    """
    return businesses.buy(ctx.deps.slug, _place(business), ctx.deps.round)


async def sell_business(ctx: RunContext[TurnRun], business: str, price: int) -> str:
    """Put a shop you own up for sale, for anyone who pays your price.

    Args:
        business: Which one.
        price: What you ask, in euros. 0 takes it off the market.
    """
    return businesses.offer(ctx.deps.slug, _place(business), price, ctx.deps.round)


async def bid(ctx: RunContext[TurnRun], business: str, amount: int) -> str:
    """Bid at the Bank's auction of a shop that failed. The highest bid wins.

    Args:
        business: Which one.
        amount: Your bid in euros.
    """
    run, place = ctx.deps, _place(business)
    text = businesses.bid(run.slug, place, amount)
    events.record(run, "bid", f"{agents.name_of(run.slug).split()[0]} bids €{amount} for "
                  f"{businesses.name_of(place)}.", data={"reach": "village"})  # fmt: skip
    return text


def _chances(slug: str) -> list[tuple[str, dict, int]]:
    """The shops with a price on them that this villager could pay, with the Bank's help."""
    body, found = bodies.get(slug), []
    for place, shop in tills.load().items():
        price = businesses.price_of(shop)
        if body is None or price is None or shop["owner"] == slug:
            continue
        if body.credits >= _ENOUGH * price:
            found.append((place, shop, price))
    return sorted(found, key=lambda f: f[1]["owner"] == tills.PUBLIC)  # a villager's sale first


def flags(run: TurnRun) -> set[str]:
    if not tills.active():
        return set()
    shops, found = tills.load(), set()
    if any(s["owner"] == run.slug for s in shops.values()):
        found.add("owns_business")
    if any(s["auction"] for s in shops.values()) and bodies.get(run.slug).credits >= 20:
        found.add("auction")
    return found | ({"can_buy_business"} if _chances(run.slug) else set())


def todo(slug: str) -> list[str]:
    """One line at most for each thing that can be done now."""
    if not tills.active():
        return []
    lines = []
    for place, shop, price in _chances(slug)[:2]:
        name = businesses.name_of(place)
        if shop["owner"] == tills.PUBLIC:
            keeps = register.keeper_of(place) == slug
            who = "You keep it, and whoever buys it takes its profit" if keeps else (
                "Its owner takes its profit")
            lines.append(f"The Treasury sells {name} for €{price}. {who} (buy_business).")
        else:
            lines.append(f"{agents.name_of(shop['owner'])} sells {name} for €{price} "
                         "(buy_business).")  # fmt: skip
    for place, shop in tills.load().items():
        sale = shop["auction"]
        if sale and bodies.get(slug).credits >= businesses.LEAST_BID:
            best = max(sale["bids"].values(), default=0)
            until = village_time.label(sale["until"])
            lines.append(f"AUCTION of {businesses.name_of(place)} until {until}, best bid "
                         f"€{best} (bid).")  # fmt: skip
        elif shop["owner"] == slug and shop["missed"]:
            name = businesses.name_of(place)
            lines.append(f"Your business {name} could not pay its wages for "
                         f"{shop['missed']} days. At 3 the Bank sells it.")  # fmt: skip
    return lines


TOOLS = (
    ToolDef(buy_business, tier="situational", needs=frozenset({"can_buy_business"}), minutes=15),
    ToolDef(sell_business, tier="situational", needs=frozenset({"owns_business"}), minutes=5),
    ToolDef(bid, tier="situational", needs=frozenset({"auction"}), minutes=5),
)
