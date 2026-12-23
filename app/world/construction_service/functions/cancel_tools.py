"""Cancelling a building project (the user's rule of 2026-12-23): the governor may cancel one at
the Government Hall, and anyone may put a cancel to the vote (``cancel_construction``). The
Treasury gets the unspent budget back (``payments.cancel``)."""

from __future__ import annotations

from pydantic_ai import RunContext

from app.foundation.common_service.models.tools import ToolDef, TurnRun
from app.world.construction_service.functions import payments

__all__ = ["TOOLS", "cancel_construction"]


async def cancel_construction(ctx: RunContext[TurnRun], contract_id: int, reason: str) -> str:
    """As governor: cancel a building project (see check_contracts for the numbers). What is
    left of its budget goes back to the Treasury, and materials not yet built in go to the
    Government Hall's store for the next project. Without a governor, the village can vote
    on it instead (submit_proposal kind cancel_construction).

    Args:
        contract_id: The project's number.
        reason: Why, in a few words (the village hears it).
    """
    run = ctx.deps
    return payments.cancel(contract_id, run.round, run.slug, reason.strip())


TOOLS = (
    ToolDef(cancel_construction, tier="place", places=frozenset({"town_hall"}),
            needs=frozenset({"office:mayor", "contract_open"}), minutes=10),
)  # fmt: skip
