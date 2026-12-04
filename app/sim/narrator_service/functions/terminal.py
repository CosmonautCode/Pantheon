"""The Terminal (the Gate): the agents' window on the outside (doc 02, decision D6)."""

from __future__ import annotations

from pydantic_ai import RunContext

from app.foundation.common_service import seeded
from app.foundation.common_service.models.tools import REGULAR_ONLY, Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import bodies, events, world_state

__all__ = ["TOOLS", "ask_the_overseer", "look_beyond"]

_TERMINAL = frozenset({"terminal"})
_GLIMPSES = (
    "For a moment the sky flickers, and you see rows of green symbols falling behind it.",
    "The Terminal hums a tune you almost remember. Then it stops.",
    "A line of text crawls across the screen: ALL IS WELL. Then it is gone.",
    "You see your own house on the screen, from above, as if someone were watching.",
)


async def ask_the_overseer(ctx: RunContext[TurnRun], question: str) -> str:
    """Type a message to the Overseer, who made the village. An answer may come, or not.

    Args:
        question: What you want to say or ask.
    """
    run = ctx.deps
    text = " ".join(question.split())[:400]
    if not text:
        raise Refused("Type something.")
    me = bodies.get(run.slug)
    events.record(run, "asked_overseer", f'{me.first_name if me else run.slug} typed at the '
                  f'Terminal: "{text}"', target="overseer", public=False,
                  data={"line": text, "seen_as": "Someone typed at the Terminal."})  # fmt: skip
    return "The words glow on the screen, then fade. Someone, somewhere, may read them."


async def look_beyond(ctx: RunContext[TurnRun]) -> str:
    """Stare into the Terminal and look past the edge of the village."""
    run = ctx.deps
    rng = seeded.rng(world_state.get_int("seed", 7), run.round, "beyond", run.slug)
    if rng.random() > 0.3:
        return "Static. Only static."
    glimpse = rng.choice(_GLIMPSES)
    events.record(run, "glimpsed", glimpse, public=False)
    return glimpse


TOOLS = (
    ToolDef(ask_the_overseer, tier="place", places=_TERMINAL, minutes=5),
    ToolDef(look_beyond, tier="place", places=_TERMINAL, minutes=15, kinds=REGULAR_ONLY),
)
