"""The Overseer (you) speaks to the village through the Terminal (decision D5)."""

from __future__ import annotations

from app.foundation.common_service import agents
from app.foundation.database_service.repositories import events
from app.sim.narrator_service.functions import world_events
from app.world.village_service import get_village_manager

__all__ = ["OVERSEER", "inbox", "message", "world_event"]

OVERSEER = "overseer"


def message(slug: str | None, text: str) -> int:
    """A message to one agent, or to everyone when ``slug`` is None."""
    if slug is not None and slug not in agents.slugs():
        raise KeyError(slug)
    line = " ".join(text.split())[:600]
    round_no = get_village_manager().current_round()
    if slug is None:
        return events.append(
            round_no, "overseer_message", actor=OVERSEER, place="terminal",
            text=f'A message from the Overseer glows on the Terminal: "{line}"',
            data={"reach": "village"},
        )  # fmt: skip
    return events.append(
        round_no, "overseer_message", actor=OVERSEER, target=slug, place="terminal",
        public=False, text=f'The Overseer speaks to you through the Terminal: "{line}"',
    )  # fmt: skip


def world_event(kind: str, text: str) -> int:
    """A world event the Overseer triggers: real effects for known kinds (sickness, shortage,
    found_item, glitch); any other kind is announced to everyone."""
    return world_events.trigger(kind, get_village_manager().current_round(), text or None)


def inbox(limit: int = 50) -> list[dict]:
    """Messages for the Overseer: typed at the Terminal, or said to its figure."""
    found = [e for e in events.latest(1500) if e["kind"] == "asked_overseer"
             or (e["kind"] == "said" and e["target"] == OVERSEER)]  # fmt: skip
    return list(reversed(found[-limit:]))
