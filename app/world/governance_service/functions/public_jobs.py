"""Public jobs (plan 14 E9): the governor pins paid work on the Square board, paid from the
Treasury. The pay is held when the job is posted, so a public job never goes unpaid.

The same task cannot be posted twice while it is on the board. A repair job is paid to whoever
repairs that place (``pay_repair``), job taken or not. A job nobody takes within a day comes off
the board and its pay goes back to the Treasury (``expire``)."""

from __future__ import annotations

from pydantic_ai import RunContext

from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import commitments, events
from app.world.economy_service import get_economy_manager
from app.world.governance_service.functions import budget, council

__all__ = [
    "ENGINEER_TASK", "OPEN_HOURS", "TOOLS", "TREASURY", "board", "expire", "pay_repair", "post",
    "post_public_job",
]  # fmt: skip

TREASURY = "treasury"
OPEN_HOURS = 24  # an untaken public job comes off the board after this
ENGINEER_TASK = "Engineer's job"  # how a repair job the engineer posts begins
_MAYOR = frozenset({"office:mayor"})
_REPAIR_WORDS = ("repair", "fix", "mend", "rebuild")


def _board(statuses: tuple[str, ...] = ("open", "taken")) -> list[dict]:
    return [j for j in commitments.involving("jobs", TREASURY, statuses) if j["poster"] == TREASURY]


def board() -> list[dict]:
    """The public jobs on the board now (open or taken)."""
    return _board()


def _same(task: str) -> str:
    return " ".join(task.lower().split()).strip(" .!")


async def post_public_job(ctx: RunContext[TurnRun], task: str, pay: int) -> str:
    """As governor: pin a paid public job on the Square board (for example, repair the Market).
    The pay comes out of the Treasury now and goes to whoever finishes the job. A repair job is
    paid to whoever repairs that place. A job nobody takes in a day comes off the board.

    Args:
        task: What needs doing.
        pay: Euros, from the Treasury.
    """
    run = ctx.deps
    if pay <= 0 or not task.strip():
        raise Refused("Say what needs doing and pay at least €1.")
    return post(run, task, pay, f"Governor {agents.name_of(run.slug)}")


def post(run: TurnRun, task: str, pay: int, by: str) -> str:
    """Pin ``task`` on the board for ``pay`` from the Treasury, posted by ``by`` (for example
    "Governor Rex Calder"). Raises ``Refused`` when the same task is already there."""
    twin = next((j for j in _board() if _same(j["task"]) == _same(task)), None)
    if twin is not None:
        raise Refused(f"Public job #{twin['id']} is already on the board for that.")
    budget.charge("repairs", pay, run.round, bool(council.members()))
    get_economy_manager().treasury_add(-pay)
    job = commitments.add(
        "jobs", poster=TREASURY, task=task.strip(), reward=pay, created_round=run.round
    )
    events.record(
        run,
        "job_posted",
        f"{by} posted a public job: "
        f"{task.strip()} (€{pay}, paid by the Treasury).",
        data={"reach": "village", "job": job, "public_record": True},
    )
    left = get_economy_manager().treasury()
    return f"Public job #{job} is on the board. The Treasury holds €{left}."


def _repairs(task: str, key: str, name: str) -> bool:
    text = task.lower()
    words = {key.replace("_", " "), name.lower().removeprefix("the ").strip()}
    return any(w in text for w in _REPAIR_WORDS) and any(w and w in text for w in words)


def pay_repair(slug: str, key: str, name: str, round_no: int) -> str:
    """``slug`` repaired place ``key``: pay them a public repair job for it. Returns the text to
    add to the repair result ("" when there is no such job)."""
    job = next((j for j in _board() if j["taker"] in (None, slug)
                and _repairs(j["task"], key, name)), None)  # fmt: skip
    if job is None or not commitments.update(
        "jobs", job["id"], taker=slug, status="paid", only_if=job["status"]
    ):
        return ""
    total = get_economy_manager().earn(slug, job["reward"])
    events.append(round_no, "job_paid", actor=slug, place=key,
                  text=f"{agents.name_of(slug)} finished a public job: {job['task']} "
                  f"(€{job['reward']} from the Treasury).",
                  data={"public_record": True, "job": job["id"]})  # fmt: skip
    return (
        f" That was public job #{job['id']}: the Treasury pays you €{job['reward']}. You "
        f"have €{total}."
    )


def expire(round_no: int) -> int:
    """Take untaken public jobs older than ``OPEN_HOURS`` off the board; refund the Treasury.
    Returns how many came off."""
    old = [j for j in _board(("open",)) if round_no - j["created_round"] >= OPEN_HOURS]
    for job in old:
        if not commitments.update("jobs", job["id"], status="expired", only_if="open"):
            continue
        get_economy_manager().treasury_add(job["reward"])
        events.append(round_no, "job_expired", actor="clerk", place="square",
                      text=f"The Clerk takes public job #{job['id']} off the board: nobody took "
                      f"\"{job['task']}\". Its €{job['reward']} goes back to the Treasury.",
                      data={"reach": "village", "public_record": True})  # fmt: skip
    return len(old)


TOOLS = (ToolDef(post_public_job, tier="situational", needs=_MAYOR, minutes=5),)
