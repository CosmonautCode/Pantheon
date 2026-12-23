"""How stories travel: in what villagers say to each other. The words are theirs; the game only sees
that a line speaks of a story the speaker knows, and notes who heard it and how much they believe.

A claim told as a fact (``tell``) about something that is in no story is a new one, with no event
behind it: the Desk shows it as untrue, but the village cannot know that.
"""

from __future__ import annotations

import re

from app.foundation.common_service import agents, seeded
from app.foundation.database_service.repositories import (
    bodies,
    events,
    observations,
    rumours,
    world_state,
)
from app.mind.relationship_service import get_relationship_manager
from app.sim.rumour_service.functions import matters, sources

__all__ = ["ALIVE", "leak", "on_round"]

ALIVE = 72  # hours a story lives without being told
FORGET = 480  # hours until it is gone for good
OPEN_AT = 4  # this many people know: it is no secret any more
_TALK = frozenset({"said", "asked", "whispered", "told", "announced"})


def _speaks_of(line: str, story: dict) -> bool:
    """Whether ``line`` is about ``story``: it names the person, and it is the same matter (a theft,
    a promise, a love), so that thanks for a report is not gossip about a broken promise."""
    name = agents.name_of(story["about"]).split()[0].lower()
    if not re.search(rf"\b{re.escape(name)}\b", line.lower()):
        return False
    return bool(matters.of(line) & matters.of(story["text"]))


def _belief(listener: str, speaker: str, story: dict, spoken_to: bool) -> float:
    with agents.use(listener):
        trust = get_relationship_manager().row(speaker)["trust"]
    sure = 0.5 + story["belief"] / 2  # nobody passes a doubt on as a certainty
    return round(trust / 100 * sure * (1 if spoken_to else 0.7), 2)


def _invented(event: dict, line: str) -> dict | None:
    """A new story out of a claim told as a fact."""
    about, claim = sources.named(line, event["actor"], event["target"]), matters.claim(line)
    if about is None or claim is None:
        return None
    found = rumours.add(about, line, f"claim:{event['id']}", event["round"], trait=claim[0],
                        sign=claim[1], weight=15)  # fmt: skip
    return {**rumours.get(found), "belief": 1.0} if found else None


def _carry(event: dict, heard: set[str]) -> None:
    """Link a spoken line to the story it tells, for everyone who heard it."""
    speaker, line = event["actor"], event["data"].get("line") or ""
    known = rumours.known_by(speaker, since=event["round"] - ALIVE)
    known = [s for s in known if s["about"] != event["target"]]  # to their face is not gossip
    story = next((s for s in known if _speaks_of(line, s)), None)
    if story is None and event["kind"] == "told":
        story = _invented(event, line)
    if story is None:
        return
    told = {(h["from_slug"], h["to_slug"]) for h in rumours.hops(story["id"])
            if event["round"] - h["round"] < 24}  # fmt: skip
    new = [s for s in sorted(heard) if s != story["about"] and (speaker, s) not in told]
    for slug in new:
        rumours.add_hop(story["id"], slug, event["round"], from_slug=speaker, words=line,
                        belief=_belief(slug, speaker, story, slug == event["target"]))  # fmt: skip
    if new:
        rumours.touch(story["id"], event["round"])
        _out(story, event["round"])


def _out(story: dict, round_no: int) -> None:
    """A secret enough people know is out, and the one it is about feels it."""
    if not story["secret"] or len(rumours.learnt(story["id"]) - {story["about"]}) < OPEN_AT:
        return
    rumours.uncover(story["id"])
    events.append(round_no, "secret_out", actor=story["about"], target=story["about"],
                  public=False, data={"rumour": story["id"]},
                  text=f"Your secret is out. People are talking: {story['text']}")  # fmt: skip


def leak(round_no: int) -> str | None:
    """A letter left lying, a door left open: one more villager learns a secret (plan 39, the Story
    Director). Returns who, or ``None``."""
    seed, found = world_state.get_int("seed", 7), []
    for story in rumours.latest(200):
        if not story["secret"] or round_no - story["last_round"] > ALIVE:
            continue
        knows = rumours.learnt(story["id"]) | {story["about"]}
        fresh = [b.slug for b in bodies.living() if b.status == "awake" and b.slug not in knows
                 and not agents.is_player(b.slug)]  # fmt: skip
        found += [(story, sorted(fresh))] if fresh else []
    if not found:
        return None
    rng = seeded.rng(seed, round_no, "leak")
    story, fresh = rng.choice(found)
    slug = rng.choice(fresh)
    rumours.add_hop(story["id"], slug, round_no)
    rumours.touch(story["id"], round_no)
    events.append(round_no, "secret_found", actor=slug, target=slug, public=False,
                  data={"rumour": story["id"]},
                  text=f"You came upon something not meant for you: {story['text']}")  # fmt: skip
    _out(story, round_no)
    return slug


def _heard_by(after: int, since_round: int) -> dict[int, set[str]]:
    """Event id: who saw or heard it."""
    found: dict[int, set[str]] = {}
    for slug in agents.slugs():
        with agents.use(slug):
            for event_id in observations.event_ids(after, since_round):
                found.setdefault(event_id, set()).add(slug)
    return found


def on_round(round_no: int) -> None:
    """Take in everything that happened since the last hour."""
    last = world_state.get_int("rumours_seen", -1)
    if last < 0:  # a world from before rumours: begin with the last day, not with its whole past
        past = [e["id"] for e in events.latest(1500) if e["round"] < round_no - 24]
        last = past[-1] if past else 0
    new = events.after(last, limit=5000)
    heard = _heard_by(last, new[0]["round"]) if new else {}
    for event in new:
        listeners = heard.get(event["id"], set()) - {event["actor"]}
        sources.start(event, listeners)
        if event["kind"] in _TALK and event["actor"] in agents.slugs():
            if event["kind"] == "whispered":  # others only see that there was a whisper
                listeners &= {event["target"]}
            _carry(event, listeners)
    sources.romances(round_no)
    rumours.prune(round_no - FORGET)
    if new or world_state.get_int("rumours_seen", -1) < 0:
        world_state.set_value("rumours_seen", new[-1]["id"] if new else last)
