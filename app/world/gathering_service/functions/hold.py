"""Village events whose hour has come: who leads, who attends, and holding them."""

from __future__ import annotations

from app.foundation.common_service import agents
from app.foundation.database_service.repositories import bodies, events, public

__all__ = ["hold", "starting"]


def starting(round_no: int) -> list[dict]:
    """Events due now, each with ``leader`` and ``attendees`` (RSVP'd, there and awake)."""
    found = []
    for event in public.events_at(round_no):
        there = {b.slug for b in bodies.at_place(event["place"]) if b.status == "awake"}
        going = set(public.rsvps(event["id"]))
        event["attendees"] = sorted((going & there) - {event["leader"]})
        event["leader_there"] = event["leader"] in there
        found.append(event)
    return found


def hold(event: dict, round_no: int) -> None:
    """Mark the event held. Everyone there enjoys it; the village hears who came."""
    public.set_event_status(event["id"], "held")
    going = set(public.rsvps(event["id"]))
    there = [b for b in bodies.at_place(event["place"]) if b.status == "awake"]
    for body in there:
        bodies.add_stats(body.slug, social=10, mood=5)
    names = ", ".join(b.first_name for b in there) or "nobody"
    missing = [agents.name_of(s).split()[0] for s in going if s not in {b.slug for b in there}]
    text = f'"{event["title"]}" took place. There: {names}.'
    if missing:
        text += f" Missing despite saying yes: {', '.join(missing)}."
    events.append(round_no, "event_held", actor=event["leader"], place=event["place"],
                  text=text, data={"reach": "village", "event": event["id"]})  # fmt: skip
