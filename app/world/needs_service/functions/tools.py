"""Body tools: check_self, rest, sleep."""

from __future__ import annotations

from pydantic_ai import RunContext

from app.foundation.common_service.models.tools import (
    ANY_TURN,
    REGULAR_ONLY,
    Refused,
    ToolDef,
    TurnRun,
)
from app.foundation.database_service.repositories import bodies, events
from app.world.needs_service.functions import describe

__all__ = ["TOOLS", "check_self", "rest", "sleep"]


async def check_self(ctx: RunContext[TurnRun]) -> str:
    """How your body feels right now."""
    body = bodies.get(ctx.deps.slug)
    return describe.describe(body) if body else "You feel nothing."


async def rest(ctx: RunContext[TurnRun]) -> str:
    """Sit and rest for half an hour: some energy and health back."""
    body = bodies.add_stats(ctx.deps.slug, energy=4, health=2)
    return f"You rest a while. Energy {body.energy}, health {body.health}."


async def sleep(ctx: RunContext[TurnRun]) -> str:
    """Go to bed at home. You sleep until you are rested; your turn ends."""
    run = ctx.deps
    body = bodies.get(run.slug)
    if body is None or body.place != body.home_place:
        raise Refused("You can only sleep in your own bed, at home.")
    bodies.update(run.slug, status="asleep")
    events.record(run, "slept", f"{body.first_name} went to bed.")
    run.ended = True
    run.mood, run.intention = run.mood or "sleepy", run.intention or "sleep"
    return "You go to bed. Your turn is over."


TOOLS = (
    ToolDef(check_self, minutes=0, kinds=ANY_TURN),
    ToolDef(rest, minutes=30, kinds=REGULAR_ONLY),
    ToolDef(sleep, tier="place", places=frozenset({"home"}), minutes=0,
            needs=frozenset({"at_own_home"}), kinds=REGULAR_ONLY),
)  # fmt: skip
