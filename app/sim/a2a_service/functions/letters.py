"""Letters (doc 05 section 1): private, delivered to the receiver's home, read there."""

from __future__ import annotations

from pydantic_ai import RunContext

from app.foundation.common_service import agents, village_time
from app.foundation.common_service.models.tools import Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import events, social_links
from app.sim.a2a_service.functions import common

__all__ = ["TOOLS", "read_letters", "send_letter"]


async def send_letter(ctx: RunContext[TurnRun], villager: str, text: str) -> str:
    """Write a private letter. It waits at their home until they read it.

    Args:
        villager: Who it is for.
        text: The letter.
    """
    run = ctx.deps
    body = common.target(run, villager)
    letter = " ".join(text.split())[:1200]
    if not letter:
        raise Refused("The page is empty.")
    social_links.add_letter(run.slug, body.slug, letter, run.round)
    me = agents.name_of(run.slug).split()[0]
    events.record(
        run, "letter_sent", f"A letter from {me} waits at your home.", target=body.slug,
        public=False, place=body.home_place,
    )  # fmt: skip
    return f"Your letter will wait at {body.first_name}'s home."


async def read_letters(ctx: RunContext[TurnRun]) -> str:
    """Read the letters waiting for you at home."""
    run = ctx.deps
    found = social_links.unread_letters(run.slug)
    if not found:
        return "No new letters."
    social_links.mark_letters_read(run.slug)
    return "\n\n".join(
        f"From {agents.name_of(f['from_slug'])} ({village_time.label(f['round'])}):\n{f['text']}"
        for f in found
    )


TOOLS = (
    ToolDef(send_letter, minutes=15),
    ToolDef(
        read_letters, tier="place", places=frozenset({"home"}),
        needs=frozenset({"at_own_home"}), minutes=5,
    ),
)  # fmt: skip
