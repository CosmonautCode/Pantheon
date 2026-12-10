"""The Statue of Themis on the cape (doc 23): villagers pray to a higher power there, and the
Overseer reads the prayers. Looking into her eyes can show a glimpse past the edge of the world.

The place keeps its old key ``terminal`` (doc 23, D2), so saves and saved maps still work.
"""

from __future__ import annotations

from pydantic_ai import RunContext

from app.foundation.common_service import seeded
from app.foundation.common_service.models.tools import REGULAR_ONLY, Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import bodies, events, world_state

__all__ = ["PLACE", "TOOLS", "look_beyond", "pray"]

PLACE = "terminal"
_AT_STATUE = frozenset({PLACE})
_GLIMPSES = (
    "For a moment the sky flickers, and you see rows of green symbols falling behind it.",
    "The statue hums a tune you almost remember. Then it stops.",
    "A line of text crawls across the stone: ALL IS WELL. Then it is gone.",
    "You see your own house in her eyes, from above, as if someone were watching.",
)


async def pray(ctx: RunContext[TurnRun], words: str) -> str:
    """Kneel before the statue of Themis and pray. Say what you hope for, fear or ask.
    An answer may come, or not.

    Args:
        words: Your prayer, in your own words.
    """
    run = ctx.deps
    text = " ".join(words.split())[:400]
    if not text:
        raise Refused("Say a prayer.")
    me = bodies.get(run.slug)
    who = me.first_name if me else run.slug
    events.record(
        run, "prayed", f'{who} prayed to Themis: "{text}"', target="overseer", public=False,
        data={"line": text, "seen_as": "Someone knelt at the statue of Themis."},
    )  # fmt: skip
    return "Your words rise into the still air around the statue. Perhaps they are heard."


async def look_beyond(ctx: RunContext[TurnRun]) -> str:
    """Look into the statue's eyes, and past them."""
    run = ctx.deps
    rng = seeded.rng(world_state.get_int("seed", 7), run.round, "beyond", run.slug)
    if rng.random() > 0.3:
        return "Only cold marble looks back."
    glimpse = rng.choice(_GLIMPSES)
    events.record(run, "glimpsed", glimpse, public=False)
    return glimpse


TOOLS = (
    ToolDef(pray, tier="place", places=_AT_STATUE, minutes=5),
    ToolDef(look_beyond, tier="place", places=_AT_STATUE, minutes=15, kinds=REGULAR_ONLY),
)
