"""Public jobs (plan 14 E9): the governor pins paid work on the Square board, paid from the
Treasury. The pay is held when the job is posted, so a public job never goes unpaid."""

from __future__ import annotations

from pydantic_ai import RunContext

from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import commitments, events
from app.world.economy_service import get_economy_manager
from app.world.governance_service.functions import budget, council

__all__ = ["TOOLS", "TREASURY", "post_public_job"]

TREASURY = "treasury"
_MAYOR = frozenset({"office:mayor"})


async def post_public_job(ctx: RunContext[TurnRun], task: str, pay: int) -> str:
    """As governor: pin a paid public job on the Square board (for example, repair the Market).
    The pay comes out of the Treasury now and goes to whoever finishes the job.

    Args:
        task: What needs doing.
        pay: Euros, from the Treasury.
    """
    run = ctx.deps
    if pay <= 0 or not task.strip():
        raise Refused("Say what needs doing and pay at least €1.")
    budget.charge("repairs", pay, run.round, bool(council.members()))
    get_economy_manager().treasury_add(-pay)
    job = commitments.add(
        "jobs", poster=TREASURY, task=task.strip(), reward=pay, created_round=run.round
    )
    events.record(
        run,
        "job_posted",
        f"Governor {agents.name_of(run.slug)} posted a public job: "
        f"{task.strip()} (€{pay}, paid by the Treasury).",
        data={"reach": "village", "job": job, "public_record": True},
    )
    left = get_economy_manager().treasury()
    return f"Public job #{job} is on the board. The Treasury holds €{left}."


TOOLS = (ToolDef(post_public_job, tier="situational", needs=_MAYOR, minutes=5),)
