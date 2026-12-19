"""A scene: the hour of an occasion has come. Those expected walk there, and up to eight of them
speak in turn. A scene turn takes the place of the speaker's normal turn, so it adds no model calls.
"""

from __future__ import annotations

from app.foundation.common_service import agents
from app.foundation.database_service.repositories import (
    bodies,
    events,
    public,
    relationships,
    social_links,
)
from app.world.disaster_service import get_disaster_manager
from app.world.gathering_service.functions import occasions
from app.world.gathering_service.functions.kinds import KINDS
from app.world.map_service import get_map_manager
from app.world.needs_service import get_needs_manager

__all__ = ["SPEAKERS", "starting"]

SPEAKERS = 8
_REFUSES = -10  # who feels this about the one it is for stays away


def _postponed(event: dict, round_no: int) -> bool:
    """Zombies about, or a fire there: a day later."""
    disasters = get_disaster_manager()
    if event["scene"] == "event" or not (
        disasters.zombies() or event["place"] in disasters.fires()
    ):
        return False
    public.move_event(event["id"], round_no + 24)
    events.append(round_no, "occasion_moved", actor="clerk", place=event["place"],
                  text=f"{occasions.headline(event['title'])} is put off until tomorrow: it is "
                  "not safe.",
                  data={"reach": "village", "event": event["id"]})  # fmt: skip
    return True


def _called_off(event: dict, round_no: int) -> bool:
    """A wedding needs both of them, and every occasion needs its place."""
    about = [bodies.get(s) for s in event["roles"].get("about", [])]
    gone = event["scene"] != "funeral" and any(b is None or b.is_dead for b in about)
    if not gone and get_map_manager().exists(event["place"]):
        return False
    public.set_event_status(event["id"], "cancelled")
    events.append(round_no, "occasion_cancelled", actor="clerk",
                  text=f"{occasions.headline(event['title'])} will not take place.",
                  data={"reach": "village", "event": event["id"]})  # fmt: skip
    return True


def _refuses(slug: str, event: dict) -> bool:
    """They do not want to: they cannot stand whoever it is for."""
    about = [s for s in (*event["roles"].get("about", []), event["leader"]) if s != slug]
    with agents.use(slug):
        feelings = [(relationships.get(a) or {}).get("feeling") or 0 for a in about]
    return any(f < _REFUSES for f in feelings) or any(social_links.avoids(slug, a) for a in about)


def _call(event: dict, round_no: int, busy: set[str]) -> dict[str, str]:
    """Those expected set out for the place. Returns why each of the others did not come."""
    missing = {}
    for slug in public.rsvps(event["id"]):
        body = bodies.get(slug)
        if body is None or body.is_dead or body.status == "away":
            continue
        if body.place == event["place"] and body.status == "awake":
            continue
        if body.status != "awake":
            missing[slug] = "asleep" if body.status == "asleep" else "unable to come"
        elif slug in busy:
            missing[slug] = "at work"
        elif get_needs_manager().urgent(body):
            missing[slug] = "not well enough"
        elif agents.is_player(slug) or _refuses(slug, event):  # the user walks their own villager
            missing[slug] = "absent"
        elif get_map_manager().bring(slug, event["place"], round_no) is None:
            missing[slug] = "kept away"
    return missing


def _frame(event: dict, slug: str, role: str, here: list[str]) -> dict:
    title, kind = event["title"], KINDS.get(event["scene"])
    where = get_map_manager().place(event["place"])
    names = ", ".join(agents.name_of(s).split()[0] for s in here[:12])
    text = f"{occasions.headline(title)} is starting now at {where.name if where else 'here'}."
    if kind is None:
        return {"text": f'The event "{title}" is starting now. Here: {names}.'}
    asked = event["roles"].get("words", {}).get(slug) or getattr(kind, role)
    return {"text": f"{text} Here: {names}.", "role": asked}


def _steps(event: dict) -> list[dict]:
    """Who speaks, in order: the one who leads, those it is for, then the guests."""
    there = {b.slug: b for b in bodies.at_place(event["place"]) if b.status == "awake"}
    going, hosts = public.rsvps(event["id"]), event["roles"].get("hosts", [])
    leader = event["leader"]
    if leader not in there and event["scene"] != "event":  # someone steps in
        leader = next((s for s in (*hosts, *going) if s in there), leader)
    order = [(leader, "leader")] + [(s, "host") for s in hosts if s != leader]
    order += [(s, "guest") for s in sorted(going) if s != leader and s not in hosts]
    here, steps = sorted(there), []
    for slug, role in order:
        if slug not in there or get_needs_manager().urgent(there[slug]):
            continue
        kind = "event_leader" if role == "leader" else "event_attendee"
        steps.append({"slug": slug, "kind": kind,
                      "trigger": _frame(event, slug, role, here)})
    return steps[:SPEAKERS]


def starting(round_no: int, busy: set[str]) -> list[dict]:
    """The scenes of this hour, each with ``steps`` (who speaks, in order) and ``missing`` (who did
    not come, and why). Everyone expected has arrived."""
    found = []
    for event in public.events_at(round_no):
        if _called_off(event, round_no) or _postponed(event, round_no):
            continue
        for slug in event["roles"].get("brought", []):  # the accused comes from the cell
            if (body := bodies.get(slug)) and body.status == "detained":
                bodies.update(slug, status="awake", status_until=None, place=event["place"])
        event["missing"] = _call(event, round_no, busy)
        event["steps"] = _steps(event)
        found.append(event)
    return found
