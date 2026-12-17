"""Tools of the east quarter: the Tavern, the Graveyard and the Black Market (the Bank's tools
live in the economy domain)."""

from __future__ import annotations

from pydantic_ai import RunContext

from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import (
    bodies,
    custom_items,
    events,
    items,
)
from app.world.economy_service import get_economy_manager
from app.world.item_service.functions import bar, catalogue, inventory
from app.world.village_service import get_village_manager

__all__ = [
    "TOOLS", "buy_contraband", "contraband_price", "fence_item", "list_contraband",
    "order_a_round", "visit_grave",
]  # fmt: skip

DRINK_PRICE = 3
_CONTRABAND_MARKUP = 1.5
_FENCE_RATE = 0.6


def _pay_keeper(buyer: str, place: str, price: int, what: str) -> int:
    """Pay the keeper of ``place`` (plan 15: money goes to them, it does not vanish)."""
    economy = get_economy_manager()
    keeper = economy.shop_owner(place)
    if keeper and keeper != buyer:
        economy.sale(buyer, keeper, price, what)
    elif not keeper:
        economy.pay(buyer, "treasury", price, what)
    return bodies.get(buyer).credits


def _name(run: TurnRun) -> str:
    return agents.name_of(run.slug).split()[0]


async def order_a_round(ctx: RunContext[TurnRun]) -> str:
    """Buy a drink at the Tavern bar: it lifts your mood and loosens your tongue, at a small
    cost to your health."""
    run = ctx.deps
    if not bar.count():
        bar.pour()  # refuses
    price = get_economy_manager().shop_price("tavern", "drink", DRINK_PRICE)
    if get_village_manager().calendar_active("Tavern night", run.round):
        price = max(1, price // 2)
    left = _pay_keeper(run.slug, "tavern", price, "A drink at the Tavern")
    bar.pour()
    bodies.add_stats(run.slug, mood=10, health=-2, energy=-2)
    events.record(run, "drank", f"{_name(run)} had a drink at the Tavern.")
    return f"You drink. It warms you. You have €{left}."


async def visit_grave(ctx: RunContext[TurnRun], villager: str) -> str:
    """Stand at the grave of someone who has died and been buried, and remember them.

    Args:
        villager: Whose grave.
    """
    run = ctx.deps
    slug = agents.slug_for(villager)
    dead = bodies.get(slug) if slug else None
    if dead is None or not dead.is_buried:
        raise Refused(f"There is no grave for {villager}. The graves here: {_graves()}.")
    bodies.add_stats(run.slug, mood=4, social=3)
    events.record(run, "mourned", f"{_name(run)} stood at {dead.first_name}'s grave.",
                  target=slug)  # fmt: skip
    return f"You stand at {dead.name}'s grave for a while. It helps, a little."


def _graves() -> str:
    return ", ".join(b.name for b in bodies.all_bodies() if b.is_buried) or "none yet"


def contraband_price(item: dict) -> int:
    base = round(item["price"] * _CONTRABAND_MARKUP)
    return get_economy_manager().shop_price("black_market", item["kind"], base)


def _contraband() -> list[dict]:
    return [c for c in custom_items.all_items() if not c["boat"]]


async def list_contraband(ctx: RunContext[TurnRun]) -> str:
    """Ask quietly what the Black Market has under the counter."""
    found = _contraband()
    if not found:
        return "Nothing under the counter today."
    return "\n".join(f"- {c['name']}: €{round(c['price'] * _CONTRABAND_MARKUP)} ({c['about']})"
                     for c in found)  # fmt: skip


async def buy_contraband(ctx: RunContext[TurnRun], item: str) -> str:
    """Buy something the honest stalls do not sell. Nobody asks, nobody records the sale.

    Args:
        item: What to buy (list_contraband shows it).
    """
    run = ctx.deps
    kind = catalogue.normalise(item)
    found = next((c for c in _contraband() if c["kind"] == kind), None)
    if found is None:
        raise Refused(f"Nobody here has {item}.")
    price = contraband_price(found)
    left = _pay_keeper(run.slug, "black_market", price, "Something from the back alley")
    inventory.grant(run.slug, kind)
    events.record(run, "contraband", f"{_name(run)} bought something in the back alley.",
                  data={"item": kind, "secret": True})  # fmt: skip
    return f"You pocket the {found['name']}. You have €{left}."


async def fence_item(ctx: RunContext[TurnRun], item: str) -> str:
    """Sell anything you carry, stolen or not, for cash and no questions (a poor price).

    Args:
        item: What to sell.
    """
    run = ctx.deps
    found = catalogue.get(item)
    if found is None:
        raise Refused(f"Nobody wants {item}.")
    item_id = inventory.take(run.slug, found.kind)
    fence = get_economy_manager().shop_owner("black_market")
    price = max(1, round(found.price * _FENCE_RATE))
    if fence and fence != run.slug:
        try:
            get_economy_manager().sale(fence, run.slug, price, "Fenced goods")
        except Refused as err:
            items.move(item_id, run.slug, "hand")
            raise Refused("The fence has no cash for it today.") from err
    items.move(item_id, None, "gone")
    total = bodies.get(run.slug).credits
    return f"Sold, no questions asked. You have €{total}."


_P = frozenset
TOOLS = (
    ToolDef(order_a_round, tier="place", places=_P({"tavern"}), minutes=20),
    ToolDef(visit_grave, tier="place", places=_P({"graveyard"}), minutes=20),
    ToolDef(list_contraband, tier="place", places=_P({"black_market"}), minutes=1),
    ToolDef(buy_contraband, tier="place", places=_P({"black_market"}), minutes=5),
    ToolDef(fence_item, tier="place", places=_P({"black_market"}), minutes=5),
)
