"""The public works account (the user's rule of 2026-12-23): the money the Treasury sets aside for
building contracts. Before, a contract's budget left the Treasury and was in no account until it
was paid out, so it fell out of the island's money while a building stood half done. Now it sits
here, is counted in the money supply, and goes to builders, deliverers, or back to the Treasury.
"""

from __future__ import annotations

from app.foundation.common_service.models.tools import Refused
from app.foundation.database_service.repositories import world_state

__all__ = ["WORKS", "add", "balance"]

WORKS = "works"
_KEY = "works_fund"


def balance() -> int:
    return world_state.get_int(_KEY, 0)


def add(amount: int) -> int:
    """Add (or with a negative amount, take) money. Refuses to go below zero."""
    held = balance() + amount
    if held < 0:
        raise Refused(f"The public works account holds only €{balance()}.")
    world_state.set_value(_KEY, held)
    return held
