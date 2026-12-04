"""Body tools: check_self, rest, sleep."""

from __future__ import annotations

from pydantic_ai import RunContext

from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import (
    ANY_TURN,
    REGULAR_ONLY,
    Refused,
    ToolDef,
    TurnRun,
)
from app.foundation.database_service.repositories import bodies, events
from app.world.needs_service.functions import describe

__all__ = ["TOOLS", "check_self", "meditate", "rest", "sit_on_bench", "sleep", "walk_with"]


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


async def meditate(ctx: RunContext[TurnRun]) -> str:
    """Sit still in the Park and breathe: your mood lifts."""
    body = bodies.add_stats(ctx.deps.slug, mood=6, energy=1)
    return f"The noise in your head settles. Mood {body.mood}."


async def sit_on_bench(ctx: RunContext[TurnRun]) -> str:
    """Sit on a Park bench and watch the village go by."""
    body = bodies.add_stats(ctx.deps.slug, mood=3, energy=2)
    events.record(ctx.deps, "sat", f"{body.first_name} sat on a bench in the Park.")
    return f"A quiet moment. Mood {body.mood}."


async def walk_with(ctx: RunContext[TurnRun], villager: str) -> str:
    """Take a walk through the Park with a villager here. Good for you both.

    Args:
        villager: Who you walk with.
    """
    run = ctx.deps
    slug = agents.slug_for(villager)
    other = bodies.get(slug) if slug else None
    if other is None or other.place != run.place or slug == run.slug or other.status != "awake":
        raise Refused(f"{villager} is not here to walk with.")
    me = bodies.add_stats(run.slug, social=8, mood=4)
    bodies.add_stats(other.slug, social=8, mood=4)
    events.record(run, "walked_with", f"{me.first_name} took a walk with {other.first_name}.",
                  target=other.slug, data={"deed": "walked"})  # fmt: skip
    return f"You walk and talk with {other.first_name} for a while."


_PARK = frozenset({"park"})
TOOLS = (
    ToolDef(check_self, minutes=0, kinds=ANY_TURN),
    ToolDef(rest, minutes=30, kinds=REGULAR_ONLY),
    ToolDef(sleep, tier="place", places=frozenset({"home"}), minutes=0,
            needs=frozenset({"at_own_home"}), kinds=REGULAR_ONLY),
    ToolDef(meditate, tier="place", places=_PARK, minutes=30, kinds=REGULAR_ONLY),
    ToolDef(sit_on_bench, tier="place", places=_PARK, minutes=20),
    ToolDef(walk_with, tier="place", places=_PARK, minutes=30, kinds=REGULAR_ONLY),
)  # fmt: skip
