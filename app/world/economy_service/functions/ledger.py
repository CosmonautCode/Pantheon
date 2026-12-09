"""Cash (£): the one currency (doc 04), stored as ``credits``. Agents' cash lives on their
body; the Treasury in ``world_state``. Nothing here creates an event: the tools that move
money do.
"""

from __future__ import annotations

from app import defaults
from app.foundation.common_service.models.tools import Refused
from app.foundation.database_service.repositories import bodies, world_state

__all__ = ["TREASURY_START", "earn", "spend", "transfer", "treasury", "treasury_add"]

TREASURY_START = defaults.TREASURY_START


def spend(slug: str, amount: int, what: str) -> int:
    """Take ``amount`` from ``slug``. Refuses when they cannot pay. Returns the balance."""
    body = bodies.get(slug)
    if body is None or amount < 0:
        raise Refused("That cannot be paid.")
    if body.credits < amount:
        raise Refused(f"{what} costs £{amount} and you have {body.credits}.")
    return bodies.add_stats(slug, credits=-amount).credits


def earn(slug: str, amount: int) -> int:
    return bodies.add_stats(slug, credits=max(0, amount)).credits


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
    return balance
