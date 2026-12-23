"""An older save's building money (the user's rule of 2026-12-23). Before the public works account,
an open contract's budget had left the Treasury and was in no account. Once, the money still in
those budgets goes into the public works account, where contracts now pay from, so it counts in
the island's money again."""

from __future__ import annotations

from app.foundation.database_service.repositories import world_state
from app.world.construction_service.functions import contracts
from app.world.economy_service import get_economy_manager

__all__ = ["adopt"]

_DONE = "works_fund_adopted"


def adopt() -> None:
    if world_state.get(_DONE):
        return
    held = sum(c["budget"] for c in contracts.active())
    if held:
        get_economy_manager().release("works", held)  # it left the Treasury long ago
    world_state.set_value(_DONE, "1")
