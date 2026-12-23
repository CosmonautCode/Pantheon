"""The Rumours page of the Desk: each story, what really happened, and who told whom in which words;
and everyone's reputation."""

from __future__ import annotations

from app.foundation.common_service import agents
from app.foundation.database_service.repositories import events, rumours, world_state
from app.mind.relationship_service import get_relationship_manager
from app.sim.rumour_service.functions import spread

__all__ = ["page"]

_HOP = ("from_slug", "to_slug", "round", "words", "belief")


def _truth(story: dict) -> dict:
    """What the log says about it: the event, a feeling the game knows of, or nothing at all."""
    if story["event_id"]:
        event = events.get(story["event_id"])
        return {"kind": "event", "text": event["text"] if event else story["text"]}
    if story["source"].startswith("love:"):
        return {"kind": "feeling", "text": "True: the game knows what they feel."}
    return {"kind": "none", "text": "Nothing like it is in the log."}


def page(limit: int = 60) -> dict:
    now, found = world_state.get_int("round", 0), []
    for story in rumours.latest(limit):
        hops = [{key: hop[key] for key in _HOP} for hop in rumours.hops(story["id"])]
        found.append({
            "id": story["id"], "about": story["about"], "trait": story["trait"],
            "sign": story["sign"], "text": story["text"], "secret": bool(story["secret"]),
            "since": story["since_round"], "last": story["last_round"],
            "alive": now - story["last_round"] < spread.ALIVE, "truth": _truth(story),
            "knows": len({hop["to_slug"] for hop in hops}), "hops": hops,
        })  # fmt: skip
    names = {s: agents.name_of(s) for s in agents.slugs()}
    return {"stories": found, "reputation": get_relationship_manager().village_repute(),
            "names": names}  # fmt: skip
