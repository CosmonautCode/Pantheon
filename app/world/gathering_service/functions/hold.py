"""Hold the events whose hour has come: those who are there enjoy it, the village hears."""

from __future__ import annotations

from app.foundation.common_service import agents
from app.foundation.database_service.repositories import bodies, events, public

__all__ = ["hold_due"]


def hold_due(round_no: int) -> int:
    held = 0
    for event in public.events_at(round_no):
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
        held += 1
    return held
