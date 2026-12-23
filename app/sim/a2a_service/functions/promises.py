"""Promises (doc 05 section 4): recorded, shown in both to-do layers, kept or broken with
fixed trust effects. ``check_due`` runs at the start of every round.
"""

from __future__ import annotations

from pydantic_ai import RunContext

from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import ANY_TURN, Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import commitments, events
from app.sim.a2a_service.functions import common, feelings

__all__ = [
    "TOOLS",
    "check_due",
    "confirm_promise",
    "promise",
    "release_promise",
    "todo_lines",
]


def _first(slug: str) -> str:
    return agents.name_of(slug).split()[0]


async def promise(ctx: RunContext[TurnRun], villager: str, what: str, within_hours: int) -> str:
    """Make a promise to a villager here. It is recorded; keeping it builds trust.

    Args:
        villager: Who you promise.
        what: What you will do.
        within_hours: By when, in village hours from now.
    """
    run = ctx.deps
    body = await common.reach(run, villager)
    due = run.round + max(1, min(72, within_hours))
    row = commitments.add(
        "promises",
        from_slug=run.slug,
        to_slug=body.slug,
        what=what.strip(),
        by_round=due,
        created_round=run.round,
    )
    events.record(
        run,
        "promised",
        f'{_first(run.slug)} promised {body.first_name}: "{what}"',
        target=body.slug,
        data={"promise": row},
    )
    return f"Promise #{row} is made."


def _promise_to(run: TurnRun, promise_id: int) -> dict:
    found = commitments.get("promises", promise_id)
    if not found or found["to_slug"] != run.slug or found["status"] != "open":
        raise Refused(f"There is no open promise #{promise_id} made to you.")
    return found


async def confirm_promise(ctx: RunContext[TurnRun], promise_id: int, kept: bool) -> str:
    """Say whether a promise made to you was kept.

    Args:
        promise_id: The promise's number.
        kept: True if they kept it, False if they broke it.
    """
    run = ctx.deps
    found = _promise_to(run, promise_id)
    status, deed = ("kept", "promise_kept") if kept else ("broken", "promise_broken")
    commitments.update("promises", promise_id, status=status, only_if="open")
    feelings.deed(run.slug, found["from_slug"], deed, run.round, found["what"])
    events.record(
        run,
        f"promise_{status}",
        f"{_first(run.slug)} says {_first(found['from_slug'])}"
        f" {status} the promise: {found['what']}.",
        data={"promise": promise_id, "public_record": True},
    )
    return f"Recorded: promise #{promise_id} was {status}."


async def release_promise(ctx: RunContext[TurnRun], promise_id: int) -> str:
    """Let someone off a promise they made you, with no hard feelings.

    Args:
        promise_id: The promise's number.
    """
    _promise_to(ctx.deps, promise_id)
    commitments.update("promises", promise_id, status="released", only_if="open")
    return f"Promise #{promise_id} is released."


def check_due(round_no: int) -> None:
    """Promises past their time without an answer count as broken."""
    for found in commitments.overdue("promises", round_no, ("open",)):
        if commitments.update("promises", found["id"], status="broken", only_if="open"):
            feelings.deed(
                found["to_slug"],
                found["from_slug"],
                "promise_broken",
                round_no,
                f"never did: {found['what']}",
            )
            events.append(
                round_no,
                "promise_broken",
                actor=found["from_slug"],
                target=found["to_slug"],
                data={"public_record": True},
                text=f"{_first(found['from_slug'])} did not keep a promise to "
                f"{_first(found['to_slug'])}: {found['what']}.",
            )


def todo_lines(slug: str) -> list[str]:
    lines = []
    for p in commitments.involving("promises", slug, ("open",)):
        who = (
            "You promised " + _first(p["to_slug"])
            if p["from_slug"] == slug
            else (_first(p["from_slug"]) + " promised you")
        )
        lines.append(f"Promise #{p['id']}: {who}: {p['what']}")
    return lines


TOOLS = (
    ToolDef(promise, minutes=2, kinds=ANY_TURN),
    ToolDef(confirm_promise, tier="situational", needs=frozenset({"promised_to"}), minutes=1),
    ToolDef(release_promise, tier="situational", needs=frozenset({"promised_to"}), minutes=1),
)
