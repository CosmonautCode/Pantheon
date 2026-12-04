"""Step 8: every agent who could hear or see an event gets it as an observation.

Delivery is idempotent: ``world_state.delivered`` holds the last event delivered, so any
code may call ``deliver_new`` (after a turn, after the needs tick, after a ruling).
"""

from __future__ import annotations

from app.foundation.common_service import agents
from app.foundation.database_service.models import Body
from app.foundation.database_service.repositories import bodies, events, observations, world_state
from app.foundation.events_service import get_event_hub
from app.mind.relationship_service import get_relationship_manager
from app.world.map_service import get_map_manager

__all__ = ["TO_ME", "deliver_new", "witnesses"]

TO_ME = "to_me"
_SEE_WHILE_ASLEEP = {"shoved", "punched", "stole", "hugged"}


def witnesses(event: dict, living: list[Body]) -> list[Body]:
    """Who perceives ``event``, besides its actor."""
    reach = event["data"].get("reach")
    maps = get_map_manager()
    if reach == "village":
        return [b for b in living if b.slug != event["actor"]]
    if reach == "members":
        members = set(event["data"].get("members", []))
        return [b for b in living if b.slug in members and b.slug != event["actor"]
                and b.status in ("awake", "detained")]  # fmt: skip
    if event["place"] is None:  # nowhere in particular: only its target learns of it
        return [b for b in living if b.slug == event["target"]]
    places = maps.shout_places(event["place"]) if reach == "shout" else (
        maps.hearing_places(event["place"])
    )  # fmt: skip
    found = []
    for body in living:
        if body.slug == event["actor"]:
            continue
        awake = body.status == "awake" or (
            body.slug == event["target"] and event["kind"] in _SEE_WHILE_ASLEEP
        )
        if (body.place in places or body.slug == event["target"]) and awake:
            found.append(body)
    return found


def _text_for(event: dict, body: Body) -> str | None:
    if event["data"].get("reach") == "members":
        return event["text"]
    if body.slug == event["target"] or event["public"]:
        return event["text"]
    return event["data"].get("seen_as")


def deliver_new() -> int:
    """Deliver every event not delivered yet. Returns how many were delivered."""
    last = world_state.get_int("delivered", 0)
    new = events.after(last)
    if not new:
        return 0
    living = [b for b in bodies.all_bodies() if b.status != "faded"]
    rel = get_relationship_manager()
    hub = get_event_hub()
    for event in new:
        for body in witnesses(event, living):
            text = _text_for(event, body)
            if not text:
                continue
            kind = TO_ME if body.slug == event["target"] else event["kind"]
            with agents.use(body.slug):
                observations.add(event["round"], kind, text, event_id=event["id"],
                                 place=event["place"], source=event["actor"])  # fmt: skip
                if event["actor"] and event["actor"] in agents.slugs():
                    rel.saw(event["actor"], event["place"] or "", event["round"])
        deed = event["data"].get("deed")
        if deed and event["target"] in agents.slugs() and event["actor"] in agents.slugs():
            rel.apply_deed(event["target"], event["actor"], deed, round_no=event["round"],
                           reason=event["text"] or deed)  # fmt: skip
        hub.publish("world.event", event=event)
    world_state.set_value("delivered", new[-1]["id"])
    return len(new)
