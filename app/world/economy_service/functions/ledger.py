"""Cash (£): the one currency (doc 04), stored as ``credits``. Agents' cash lives on their
body; the Treasury in ``world_state``. Nothing here creates an event: the tools that move
money do.
"""

from __future__ import annotations

from app.foundation.common_service.models.tools import Refused
from app.foundation.database_service.repositories import bodies, metric_flows, world_state

__all__ = ["TREASURY_START", "earn", "spend", "transfer", "treasury", "treasury_add"]

TREASURY_START = 1000


def spend(slug: str, amount: int, what: str) -> int:
    """Take ``amount`` from ``slug``. Refuses when they cannot pay. Returns the balance."""
    body = bodies.get(slug)
    if body is None or amount < 0:
        raise Refused("That cannot be paid.")
    if body.credits < amount:
        raise Refused(f"{what} costs £{amount} and you have {body.credits}.")
    balance = bodies.add_stats(slug, credits=-amount).credits
    metric_flows.add(world_state.get_int("round"), money_spent=amount)
    return balance


def earn(slug: str, amount: int) -> int:
    earned = max(0, amount)
    balance = bodies.add_stats(slug, credits=earned).credits
    metric_flows.add(world_state.get_int("round"), money_earned=earned)
    return balance


def transfer(payer: str, payee: str, amount: int, what: str) -> int:
    if amount <= 0:
        raise Refused("Give at least £1.")
    left = spend(payer, amount, what)
    earn(payee, amount)
    return left


def treasury() -> int:
    return world_state.get_int("treasury", TREASURY_START)


def treasury_add(amount: int) -> int:
    """Add (or with a negative amount, take) cash. Refuses to go below zero."""
    balance = treasury() + amount
    if balance < 0:
        raise Refused(f"The Treasury holds only £{treasury()}.")
    world_state.set_value("treasury", balance)
    metric_flows.add(
        world_state.get_int("round"),
        money_earned=max(0, amount),
        money_spent=max(0, -amount),
    )
    return balance
