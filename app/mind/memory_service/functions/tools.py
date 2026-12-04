"""Memory tools the model may call (HyenaBot's, with the village's provenance)."""

from __future__ import annotations

from pydantic_ai import RunContext

from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import ANY_TURN, Refused, ToolDef, TurnRun
from app.mind.memory_service.functions import recall, store

__all__ = ["TOOLS", "forget_memory", "save_memory", "search_memory"]


async def save_memory(
    ctx: RunContext[TurnRun], text: str, about: str | None = None, secret: bool = False
) -> str:
    """Keep something in long-term memory: a fact, a feeling, a plan, a lesson.

    Args:
        text: What to remember, in one or two plain sentences.
        about: The villager it is about, if any (a name).
        secret: True if you must not share it with others.
    """
    if not text.strip():
        raise Refused("There is nothing to remember.")
    about_slug = agents.slug_for(about) if about else None
    memory_id = await recall.remember(
        text, round=ctx.deps.round, kind="memory", about=about_slug, secret=secret
    )
    return f"Remembered (memory {memory_id})."


async def search_memory(ctx: RunContext[TurnRun], query: str) -> str:
    """Search your long-term memory.

    Args:
        query: What you are trying to remember.
    """
    found = await recall.recall(query, limit=6, now_round=ctx.deps.round)
    if not found:
        return "Nothing comes to mind."
    return "\n".join(f"{m.id}. {recall.describe(m)}" for m in found)


async def forget_memory(ctx: RunContext[TurnRun], memory_id: int) -> str:
    """Let go of a memory you no longer believe or need.

    Args:
        memory_id: The number shown by search_memory.
    """
    if not store.archive([memory_id]):
        raise Refused(f"There is no memory {memory_id}.")
    return f"Memory {memory_id} is set aside."


TOOLS = (
    ToolDef(save_memory, minutes=1, kinds=ANY_TURN),
    ToolDef(search_memory, minutes=1),
    ToolDef(forget_memory, tier="place", places=frozenset({"home"}), minutes=1),
)
