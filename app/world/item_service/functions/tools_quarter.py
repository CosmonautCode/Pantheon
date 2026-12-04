"""Tools of the east quarter: the Tavern, the Bank, the Graveyard and the Black Market."""

from __future__ import annotations

import json

from pydantic_ai import RunContext

from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import (
    bodies,
    custom_items,
    events,
    items,
    world_state,
)
from app.world.economy_service import get_economy_manager
from app.world.item_service.functions import catalogue, inventory

__all__ = [
    "TOOLS", "buy_contraband", "order_a_round", "check_savings", "deposit", "fence_item",
    "list_contraband", "savings", "visit_grave", "withdraw",
]  # fmt: skip

DRINK_PRICE = 3
_CONTRABAND_MARKUP = 1.5
_FENCE_RATE = 0.6


def _name(run: TurnRun) -> str:
    return agents.name_of(run.slug).split()[0]


async def order_a_round(ctx: RunContext[TurnRun]) -> str:
    """Buy a drink at the Tavern bar: it lifts your mood and loosens your tongue, at a small
    cost to your health."""
    run = ctx.deps
    left = get_economy_manager().spend(run.slug, DRINK_PRICE, "A drink at the Tavern")
    bodies.add_stats(run.slug, mood=10, health=-2, energy=-2)
    events.record(run, "drank", f"{_name(run)} had a drink at the Tavern.")
    return f"You drink. It warms you. You have £{left}."


def savings() -> dict[str, int]:
    return json.loads(world_state.get("bank_savings") or "{}")


def _save(found: dict[str, int]) -> None:
    world_state.set_value("bank_savings", json.dumps(found))


async def check_savings(ctx: RunContext[TurnRun]) -> str:
    """See how much you have saved at the Bank. Savings cannot be stolen."""
    return f"You have £{savings().get(ctx.deps.slug, 0)} saved at the Bank."


async def deposit(ctx: RunContext[TurnRun], amount: int) -> str:
    """Put cash into the Bank, where nobody can steal it.

    Args:
        amount: How many pounds to save.
    """
    run = ctx.deps
    if amount <= 0:
        raise Refused("Deposit at least £1.")
    get_economy_manager().spend(run.slug, amount, "A deposit at the Bank")
    found = savings()
    found[run.slug] = found.get(run.slug, 0) + amount
    _save(found)
    events.record(run, "deposited", f"{_name(run)} made a deposit at the Bank.")
    return f"Saved. You have £{found[run.slug]} at the Bank."


async def withdraw(ctx: RunContext[TurnRun], amount: int) -> str:
    """Take cash out of your Bank savings.

    Args:
        amount: How many pounds to take out.
    """
    run = ctx.deps
    found = savings()
    if amount <= 0 or amount > found.get(run.slug, 0):
        raise Refused(f"You have £{found.get(run.slug, 0)} saved.")
    found[run.slug] -= amount
    _save(found)
    total = get_economy_manager().earn(run.slug, amount)
    return f"You take out £{amount}. You carry £{total}."


async def visit_grave(ctx: RunContext[TurnRun], villager: str) -> str:
    """Stand at the grave of someone who has died, and remember them.

    Args:
        villager: Whose grave.
    """
    run = ctx.deps
    slug = agents.slug_for(villager)
    dead = bodies.get(slug) if slug else None
    if dead is None or dead.status != "faded":
        raise Refused(f"There is no grave for {villager}. The graves here: {_graves()}.")
    bodies.add_stats(run.slug, mood=4, social=3)
    events.record(run, "mourned", f"{_name(run)} stood at {dead.first_name}'s grave.",
                  target=slug)  # fmt: skip
    return f"You stand at {dead.name}'s grave for a while. It helps, a little."


def _graves() -> str:
    return ", ".join(b.name for b in bodies.all_bodies() if b.status == "faded") or "none yet"


def _contraband() -> list[dict]:
    return [c for c in custom_items.all_items() if not c["boat"]]


async def list_contraband(ctx: RunContext[TurnRun]) -> str:
    """Ask quietly what the Black Market has under the counter."""
    found = _contraband()
    if not found:
        return "Nothing under the counter today."
    return "\n".join(f"- {c['name']}: £{round(c['price'] * _CONTRABAND_MARKUP)} ({c['about']})"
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
    price = round(found["price"] * _CONTRABAND_MARKUP)
    left = get_economy_manager().spend(run.slug, price, "Something from the back alley")
    inventory.grant(run.slug, kind)
    events.record(run, "contraband", f"{_name(run)} bought something in the back alley.",
                  data={"item": kind, "secret": True})  # fmt: skip
    return f"You pocket the {found['name']}. You have £{left}."


async def fence_item(ctx: RunContext[TurnRun], item: str) -> str:
    """Sell anything you carry, stolen or not, for cash and no questions (a poor price).

    Args:
        item: What to sell.
    """
    run = ctx.deps
    found = catalogue.get(item)
    if found is None:
        raise Refused(f"Nobody wants {item}.")
    items.move(inventory.take(run.slug, found.kind), None, "gone")
    total = get_economy_manager().earn(run.slug, max(1, round(found.price * _FENCE_RATE)))
    return f"Sold, no questions asked. You have £{total}."


_P = frozenset
TOOLS = (
    ToolDef(order_a_round, tier="place", places=_P({"tavern"}), minutes=20),
    ToolDef(check_savings, tier="place", places=_P({"bank"}), minutes=1),
    ToolDef(deposit, tier="place", places=_P({"bank"}), minutes=5),
    ToolDef(withdraw, tier="place", places=_P({"bank"}), minutes=5),
    ToolDef(visit_grave, tier="place", places=_P({"graveyard"}), minutes=20),
    ToolDef(list_contraband, tier="place", places=_P({"black_market"}), minutes=1),
    ToolDef(buy_contraband, tier="place", places=_P({"black_market"}), minutes=5),
    ToolDef(fence_item, tier="place", places=_P({"black_market"}), minutes=5),
)
