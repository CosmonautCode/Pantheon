"""What the village gathers for, and when: something happens (a marriage, a burial, a place built,
an election won), and an occasion is booked and announced. Nobody has to think of it (plan 39,
feature 5).

State: ``world_state["occasions_seen"]``, the last event looked at for a cause.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.foundation.common_service import agents, village_time
from app.foundation.database_service.repositories import (
    bodies,
    events,
    public,
    relationships,
    town,
    world_state,
)
from app.world.map_service import get_map_manager

__all__ = ["KINDS", "Kind", "book", "find_causes", "headline", "todo"]

INVITED = 7  # besides those it is for
DISLIKE = -20  # nobody asks someone they feel this about


@dataclass(frozen=True)
class Kind:
    place: str  # empty: the place it is about
    hour: int
    notice: int  # hours between the cause and the occasion, at least
    title: str
    mood: int  # what being there gives
    social: int
    leader: str  # what each is asked to do there
    host: str
    guest: str


KINDS = {
    "wedding": Kind("square", 14, 16, "the wedding of {who}", 12, 15,
                    "You lead the wedding. Welcome everyone, say what these two are to each other, "
                    "and ask them for their vows",
                    "This is your wedding. Make your vow, in your own words",
                    "You are a guest. Wish the couple well, or say what they mean to you"),
    "funeral": Kind("graveyard", 16, 2, "the funeral of {who}", 6, 12,
                    "You lead the funeral. Say who they were, and what the island has lost",
                    "You were close to them. Say your goodbye",
                    "You came to say goodbye. Share one memory, or comfort someone"),
    "opening": Kind("", 12, 3, "the opening of {who}", 8, 10,
                    "You open it. Say what it is for, and thank those who built it",
                    "You helped to make this happen. Say a few words",
                    "You are a guest. Say what you think of it, or what it should do for you"),
    "inauguration": Kind("square", 11, 3, "the inauguration of {who}", 5, 10,
                         "You take office today. Say what you will do for the village",
                         "Say a few words to the village",
                         "Congratulate the governor, or tell them what you expect of them"),
    "feast": Kind("square", 18, 3, "a feast for the whole village", 12, 15,
                  "You host the feast. Welcome everyone and raise a glass to something",
                  "You are at the head of the table. Say a few words",
                  "Enjoy it: talk to someone, tell a story or make a toast"),
    "debate": Kind("square", 17, 3, "a debate between {who}", 3, 10,
                   "You speak first. Say why it should be you, and answer the other",
                   "Answer them. Say why it should be you",
                   "Ask one of them a question, or say whose side you are on"),
    "contest": Kind("port", 10, 3, "a fishing contest", 8, 12,
                    "You run the contest. Explain it, and cheer people on",
                    "Boast a little, and cast your line",
                    "Boast a little, cheer, or tease someone"),
}  # fmt: skip


def headline(title: str) -> str:
    """A title at the start of a sentence (``capitalize`` would lower the names in it)."""
    return title[0].upper() + title[1:]


def _names(slugs: list[str]) -> str:
    return " and ".join(agents.name_of(s).split()[0] for s in slugs)


def _when(kind: Kind, round_no: int) -> int:
    """The next ``kind.hour`` with enough notice, at an hour with nothing else planned."""
    taken = {e["round"] for e in public.events_planned()}
    found = round_no + kind.notice
    while village_time.hour_of(found) != kind.hour:
        found += 1
    while found in taken:
        found += 1
    return found


def _warmth(slug: str, other: str) -> int:
    with agents.use(slug):
        row = relationships.get(other) or {}
    return int(row.get("feeling") or 0) + int(row.get("romance") or 0)


def _closest(about: list[str], but: set[str], *, theirs: bool) -> list[str]:
    """The living, dearest first. ``theirs``: by what the villagers feel for ``about`` (a funeral),
    else by what ``about`` feel for them."""
    found = []
    for body in bodies.living():
        if body.slug in but or body.status == "away":
            continue
        warm = [_warmth(body.slug, a) if theirs else _warmth(a, body.slug) for a in about]
        if not warm or min(warm) > DISLIKE:
            found.append((-sum(warm), body.slug))
    return [slug for _, slug in sorted(found)]


def book(
    scene: str, round_no: int, *, about: list[str], hosts: list[str] | None = None,
    leader: str | None = None, place: str | None = None, name: str = "",
) -> int | None:  # fmt: skip
    """Plan an occasion and tell the village. ``about``: whom it is for. Returns the event's id, or
    ``None`` when there is nobody to lead it or nowhere to hold it."""
    kind, hosts = KINDS[scene], hosts or []
    key = place or kind.place
    if not get_map_manager().exists(key):
        return None
    near = _closest(about or hosts, {*about, *hosts}, theirs=scene == "funeral")
    leads = leader or next((s for s in near if not agents.is_player(s)), None)
    if leads is None:
        return None
    guests = [s for s in near if s != leads][: max(0, INVITED - len({*hosts} - {leads}))]
    title, when = kind.title.format(who=name or _names(about)), _when(kind, round_no)
    event_id = public.add_event(leads, title, key, when, scene=scene, roles={
        "about": about, "hosts": [h for h in hosts if h != leads], "guests": guests})  # fmt: skip
    for slug in (*hosts, *guests):
        public.rsvp(event_id, slug)
    where = get_map_manager().place(key).name
    text = (f"{headline(title)} is at {where}, {village_time.label(when)}. "
            "Everyone is welcome.")  # fmt: skip
    events.append(round_no, "occasion_booked", actor="clerk", place=key, text=text,
                  data={"reach": "village", "event": event_id, "scene": scene})  # fmt: skip
    return event_id


def _governor(*but: str) -> str | None:
    found = town.holder("mayor")
    body = bodies.get(found) if found else None
    return found if body and not body.is_dead and found not in but else None


def _cause(event: dict, round_no: int) -> None:
    kind, data = event["kind"], event["data"]
    if kind == "married":
        pair = [event["target"], event["actor"]]
        book("wedding", round_no, about=pair, hosts=pair, leader=_governor(*pair))
    elif kind == "buried":
        dead = event["target"]
        near = _closest([dead], {dead}, theirs=True)
        book("funeral", round_no, about=[dead], hosts=near[1:2], leader=near[0] if near else None)
    elif kind == "place_built":
        name = get_map_manager().place(event["place"])
        if name is not None:
            book("opening", round_no, about=[], leader=_governor(), place=event["place"],
                 name=name.name)  # fmt: skip
    elif kind == "election_result" and data.get("winner"):
        winner = data["winner"]
        book("inauguration", round_no, about=[winner], hosts=[winner], leader=winner)


def find_causes(round_no: int) -> None:
    """Book what the last hour's events call for."""
    last = world_state.get_int("occasions_seen", -1)
    if last < 0:  # a world from before occasions: its past weddings are not held again
        newest = events.latest(1)
        world_state.set_value("occasions_seen", newest[-1]["id"] if newest else 0)
        return
    new = events.after(last, limit=5000)
    for event in new:
        _cause(event, round_no)
    if new:
        world_state.set_value("occasions_seen", new[-1]["id"])


def todo(slug: str, round_no: int) -> list[str]:
    """The next occasion ``slug`` is expected at, within a day."""
    for event in public.events_planned():
        if not round_no <= event["round"] <= round_no + 24 or slug not in public.rsvps(event["id"]):
            continue
        where, when = get_map_manager().place(event["place"]), village_time.label(event["round"])
        role = "You lead" if slug == event["leader"] else "You are expected at"
        return [f"{role} {event['title']}: {where.name if where else event['place']}, {when}."]
    return []
