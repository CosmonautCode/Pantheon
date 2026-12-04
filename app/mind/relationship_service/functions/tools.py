"""Relationship tools the model may call."""

from __future__ import annotations

from pydantic_ai import RunContext

from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import Refused, ToolDef, TurnRun
from app.mind.relationship_service.functions import views

__all__ = ["TOOLS", "note_about", "think_about"]


def _slug(name: str) -> str:
    slug = agents.slug_for(name)
    if slug is None:
        raise Refused(f"There is nobody called {name} in the village.")
    return slug


async def note_about(ctx: RunContext[TurnRun], villager: str, note: str) -> str:
    """Write a private note about a villager, to remember how you see them.

    Args:
        villager: Their name.
        note: The note, one sentence.
    """
    views.add_note(_slug(villager), note)
    return f"Noted about {villager}."


async def think_about(ctx: RunContext[TurnRun], villager: str) -> str:
    """Recall how you see a villager: trust, feelings, your notes.

    Args:
        villager: Their name.
    """
    return views.describe(_slug(villager), full=True)


TOOLS = (ToolDef(note_about, minutes=1), ToolDef(think_about, minutes=0))
