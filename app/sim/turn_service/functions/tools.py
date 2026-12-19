"""The turn's own tool: ``end_turn`` (required, last)."""

from __future__ import annotations

from pydantic_ai import RunContext

from app.foundation.common_service.models.tools import ANY_TURN, ToolDef, TurnRun

__all__ = ["TOOLS", "end_turn"]


async def end_turn(ctx: RunContext[TurnRun], mood: str, intention: str) -> str:
    """Finish your turn. Always call this last, also after you go to sleep.

    Args:
        mood: Two or three words for how you feel, e.g. "tired but hopeful".
        intention: What you mean to do next, in a short phrase.
    """
    run = ctx.deps
    run.mood = " ".join(mood.split())[:40]
    run.intention = " ".join(intention.split())[:120]
    run.ended = True
    return "Your turn is over. Do not call any more tools. Reply with the single word: done."


# Free: a turn whose actions are used up can still end, and keep its mood and plan.
TOOLS = (
    ToolDef(end_turn, minutes=0, kinds=ANY_TURN, statuses=frozenset({"awake", "detained"}),
            free=True),
)  # fmt: skip
