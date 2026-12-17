"""The Overseer (you) speaks to the village. Villagers hear a higher power (doc 23): a voice
in the mind, or the Statue of Themis. They never hear the word Overseer."""

from __future__ import annotations

from app.foundation.common_service import agents
from app.foundation.database_service.repositories import events
from app.sim.narrator_service.functions import god, world_events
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
            text=f'The statue of Themis speaks, and everyone hears it: "{line}"',
            data={"reach": "village"},
        )  # fmt: skip
    return events.append(
        # No place: a voice in the mind reaches its one listener, asleep or awake (perceive.py).
        round_no, "overseer_message", actor=OVERSEER, target=slug, place=None,
        public=False, text=f'A voice that is not your own speaks in your mind: "{line}"',
    )  # fmt: skip


def world_event(kind: str, text: str) -> int:
    """A world event the Overseer triggers: real effects for known kinds (sickness, shortage,
    found_item, glitch); any other kind is announced to everyone."""
    found = world_events.trigger(kind, get_village_manager().current_round(), text or None)
    god.broadcast()  # doc 35: the map shows it at once
    return found


def inbox(limit: int = 50) -> list[dict]:
    """Messages for the Overseer: prayers at the statue (``asked_overseer`` in old saves), or
    lines said to its figure."""
    found = [e for e in events.latest(1500) if e["kind"] in ("prayed", "asked_overseer")
             or (e["kind"] == "said" and e["target"] == OVERSEER)]  # fmt: skip
    return list(reversed(found[-limit:]))
