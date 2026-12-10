"""Jobs (doc 05 section 4): a public task with a reward held in escrow until the poster pays."""

from __future__ import annotations

from pydantic_ai import RunContext

from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import commitments, events
from app.sim.a2a_service.functions import feelings
from app.world.economy_service import get_economy_manager

__all__ = [
    "TOOLS",
    "TREASURY",
    "browse_jobs",
    "finish_job",
    "open_public",
    "pay_job",
    "post_job",
    "take_job",
]

_SQUARE = frozenset({"square"})


TREASURY = "treasury"  # public jobs, posted by the governor and paid from the Treasury


def _first(slug: str | None) -> str:
    return "the Treasury" if slug == TREASURY else agents.name_of(slug).split()[0]


def _job(job_id: int, status: str) -> dict:
    found = commitments.get("jobs", job_id)
    if not found or found["status"] != status:
        raise Refused(f"There is no {status} job #{job_id}.")
    return found


async def post_job(ctx: RunContext[TurnRun], task: str, reward: int) -> str:
    """Pin a job on the Square board. The reward is held until you pay it.

    Args:
        task: What needs doing.
        reward: Cash you will pay, in euros.
    """
    run = ctx.deps
    if reward <= 0:
        raise Refused("Offer at least €1.")
    get_economy_manager().spend(run.slug, reward, "That reward")
    job = commitments.add(
        "jobs", poster=run.slug, task=task.strip(), reward=reward, created_round=run.round
    )
    events.record(run, "job_posted", f"{_first(run.slug)} posted a job: {task} (€{reward}).")
    return f"Job #{job} is on the board."


async def browse_jobs(ctx: RunContext[TurnRun]) -> str:
    """Read the jobs on the Square board."""
    found = _all_open()
    if not found:
        return "The job board is empty."
    return "\n".join(
        f"#{j['id']} {j['task']} - €{j['reward']} (from {_first(j['poster'])})" for j in found
    )


def _all_open() -> list[dict]:
    return [
        j
        for slug in (*agents.slugs(), TREASURY)
        for j in commitments.involving("jobs", slug, ("open",))
        if j["poster"] == slug
    ]


def open_public() -> list[dict]:
    return commitments.involving("jobs", TREASURY, ("open",))


async def take_job(ctx: RunContext[TurnRun], job_id: int) -> str:
    """Take a job from the board.

    Args:
        job_id: The job's number.
    """
    run = ctx.deps
    found = _job(job_id, "open")
    if found["poster"] == run.slug:
        raise Refused("That is your own job.")
    commitments.update("jobs", job_id, taker=run.slug, status="taken", only_if="open")
    events.record(
        run,
        "job_taken",
        f"{_first(run.slug)} took {_first(found['poster'])}'s job: {found['task']}.",
        target=found["poster"],
    )
    return f"Job #{job_id} is yours. Tell {_first(found['poster'])} when it is done."


async def finish_job(ctx: RunContext[TurnRun], job_id: int) -> str:
    """Say you have done a job you took.

    Args:
        job_id: The job's number.
    """
    run = ctx.deps
    found = _job(job_id, "taken")
    if found["taker"] != run.slug:
        raise Refused("You did not take that job.")
    if found["poster"] == TREASURY:  # the pay is already held: it is paid out now
        commitments.update("jobs", job_id, status="paid", only_if="taken")
        total = get_economy_manager().earn(run.slug, found["reward"])
        events.record(
            run,
            "job_paid",
            f"{_first(run.slug)} finished a public job: {found['task']} (€{found['reward']}).",
            data={"public_record": True},
        )
        return f"Done. The Treasury pays you €{found['reward']}. You have €{total}."
    commitments.update("jobs", job_id, status="done", only_if="taken")
    events.record(
        run,
        "job_done",
        f"{_first(run.slug)} says the job is done: {found['task']}.",
        target=found["poster"],
    )
    return "You told them. They pay when they are satisfied."


async def pay_job(ctx: RunContext[TurnRun], job_id: int) -> str:
    """Pay the reward for a job done for you.

    Args:
        job_id: The job's number.
    """
    run = ctx.deps
    found = commitments.get("jobs", job_id)
    if not found or found["poster"] != run.slug or found["status"] not in ("taken", "done"):
        raise Refused(f"You have no job #{job_id} to pay.")
    commitments.update("jobs", job_id, status="paid")
    get_economy_manager().earn(found["taker"], found["reward"])
    feelings.deed(found["taker"], run.slug, "fair_trade", run.round, "paid me for a job")
    events.record(
        run,
        "job_paid",
        f"{_first(run.slug)} paid {_first(found['taker'])} €{found['reward']} for a job.",
        target=found["taker"],
        data={"deed": "helped"},
    )
    return f"Paid €{found['reward']}."


TOOLS = (
    ToolDef(post_job, tier="place", places=_SQUARE, minutes=5),
    ToolDef(browse_jobs, tier="place", places=_SQUARE, minutes=2),
    ToolDef(take_job, tier="place", places=_SQUARE, minutes=2),
    ToolDef(finish_job, tier="situational", needs=frozenset({"job_taken"}), minutes=1),
    ToolDef(pay_job, tier="situational", needs=frozenset({"job_posted"}), minutes=2),
)
