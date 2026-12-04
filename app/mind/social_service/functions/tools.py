"""Diary, soul, to-do and self-care tools (HyenaBot's social tools, in the village)."""

from __future__ import annotations

from pydantic_ai import RunContext

from app.foundation.common_service import village_time
from app.foundation.common_service.models.tools import (
    REGULAR_ONLY,
    Refused,
    ToolDef,
    TurnRun,
)
from app.foundation.database_service.repositories import journal
from app.mind.social_service.functions import background

__all__ = [
    "TOOLS",
    "add_todo",
    "done_todo",
    "propose_soul_entry",
    "read_diary",
    "self_care",
    "write_diary",
]

_SOUL_LIMIT = 12


async def write_diary(ctx: RunContext[TurnRun], text: str) -> str:
    """Write in your private diary.

    Args:
        text: The entry, in your own words.
    """
    journal.add_diary(village_time.day_of(ctx.deps.round), "self", text.strip(), ctx.deps.round)
    return "Written in your diary."


async def read_diary(ctx: RunContext[TurnRun]) -> str:
    """Read your last diary entries."""
    entries = journal.diary(limit=4)
    if not entries:
        return "Your diary is empty."
    return "\n".join(f"Day {e['day']}: {e['text']}" for e in entries)


async def propose_soul_entry(ctx: RunContext[TurnRun], text: str) -> str:
    """Add a lasting truth about yourself, such as "I never forgive a thief".

    Args:
        text: One sentence in the first person.
    """
    if len(journal.soul()) >= _SOUL_LIMIT:
        raise Refused("You already hold many truths about yourself. Live with them a while.")
    journal.add_soul(text.strip(), "approved", ctx.deps.round)
    return "That is part of who you are now."


async def add_todo(ctx: RunContext[TurnRun], text: str) -> str:
    """Add something to your to-do list.

    Args:
        text: What you mean to do.
    """
    todo_id = journal.add_todo(text.strip(), ctx.deps.round)
    return f"Added to your list (#{todo_id})."


async def done_todo(ctx: RunContext[TurnRun], todo_id: int) -> str:
    """Tick off a to-do item.

    Args:
        todo_id: Its number.
    """
    if not journal.finish_todo(todo_id):
        raise Refused(f"There is no open item #{todo_id}.")
    return f"#{todo_id} done."


async def self_care(ctx: RunContext[TurnRun]) -> str:
    """At home: sit quietly and tidy your memories, so you remember better."""
    merged = await background.self_care(ctx.deps.round)
    if not merged:
        return "Your mind is already in order."
    return f"You sort through your memories and fold {merged} of them into a few clear ones."


TOOLS = (
    ToolDef(write_diary, minutes=5),
    ToolDef(read_diary, tier="place", places=frozenset({"home"}), minutes=2),
    ToolDef(propose_soul_entry, minutes=1),
    ToolDef(add_todo, minutes=0),
    ToolDef(done_todo, minutes=0),
    ToolDef(self_care, tier="place", places=frozenset({"home"}), minutes=30,
            needs=frozenset({"at_own_home"}), kinds=REGULAR_ONLY),
)  # fmt: skip
