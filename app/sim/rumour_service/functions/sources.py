"""Where stories start: deeds someone saw, deeds nobody saw (a secret of whoever did them), private
words, and loves that are not for everyone to know.

Who knows what comes from the observations each villager was given, so a story never starts with
someone who was not there.
"""

from __future__ import annotations

from app import defaults
from app.foundation.common_service import agents, seeded
from app.foundation.database_service.models import Body
from app.foundation.database_service.repositories import (
    bodies,
    relationships,
    rumours,
    world_state,
)
from app.sim.a2a_service import get_a2a_manager
from app.sim.rumour_service.functions import matters

__all__ = ["DEEDS", "named", "romances", "start"]

DEEDS = {  # event kind: (the part of a reputation, for or against, how much it weighs)
    "stole": ("honest", -1, 25), "broke_in": ("honest", -1, 20), "fraud": ("honest", -1, 30),
    "blackmailed": ("honest", -1, 30), "contraband": ("honest", -1, 10),
    "promise_broken": ("honest", -1, 12), "promise_kept": ("honest", 1, 10),
    "wage_unpaid": ("honest", -1, 15), "loan_defaulted": ("honest", -1, 15),
    "killed": ("peaceful", -1, 45), "attacked": ("peaceful", -1, 30),
    "arson": ("peaceful", -1, 35), "punched": ("peaceful", -1, 20),
    "shoved": ("peaceful", -1, 8), "insulted": ("peaceful", -1, 4),
    "gave": ("generous", 1, 8), "helped": ("generous", 1, 8), "lent": ("generous", 1, 10),
    "treated": ("generous", 1, 8), "taught": ("capable", 1, 8), "crafted": ("capable", 1, 6),
    "skill_up": ("capable", 1, 10),
}  # fmt: skip
_OFTEN = frozenset({"gave", "helped", "treated", "taught", "crafted", "insulted", "contraband"})
IN_LOVE = 60  # romance from here on is more than friendship
_NOTICE = 0.10  # an hour: the chance someone with them notices


def _first(slug: str) -> str:
    return agents.name_of(slug).split()[0]


def named(text: str, *but: str | None) -> str | None:
    """The villager a text speaks of by name, other than ``but``."""
    words = {w.strip(".,!?;:'\"()").removesuffix("'s").lower() for w in text.split()}
    return next((s for s in agents.slugs() if s not in but and _first(s).lower() in words), None)


def _seen(rumour_id: int, who: set[str], round_no: int) -> None:
    for slug in sorted(who):
        rumours.add_hop(rumour_id, slug, round_no)


def _whisper(event: dict) -> None:
    line = event["data"].get("line") or ""
    about = named(line, event["actor"], event["target"])
    if about is None or not matters.of(line):  # most whispers are no secret worth telling
        return
    text = f'{_first(event["actor"])} whispered to {_first(event["target"])}: "{line[:140]}"'
    found = rumours.add(about, text, f"event:{event['id']}", event["round"], secret=True,
                        event_id=event["id"])  # fmt: skip
    if found:
        _seen(found, {event["actor"], event["target"]}, event["round"])


def start(event: dict, saw: set[str]) -> None:
    """The story an event starts, if it does. ``saw``: who saw or heard it, besides its actor."""
    kind, actor = event["kind"], event["actor"]
    if actor not in agents.slugs():
        return
    if kind == "whispered" and event["target"] in agents.slugs():
        _whisper(event)
        return
    if kind not in DEEDS:
        return
    trait, sign, weight = DEEDS[kind]
    hidden = kind == "contraband" or (kind in defaults.CRIMES and not saw)
    source = f"event:{event['id']}"
    if kind in _OFTEN:  # everyday deeds: one story of a kind a day is enough
        source = f"day:{actor}:{kind}:{event['round'] // 24}"
    found = rumours.add(actor, event["text"] or kind, source, event["round"], trait=trait,
                        sign=sign, weight=weight, event_id=event["id"], secret=hidden)  # fmt: skip
    if found:
        _seen(found, saw | ({actor} if hidden else set()), event["round"])


def _partners() -> dict[str, str]:
    """Who everyone knows to be a couple: the married, and those who came as one."""
    found = {}
    for a, b, _, _, romance in defaults.STARTING_TIES:
        if romance >= IN_LOVE:
            found |= {a: b, b: a}
    for slug in agents.slugs():
        spouse = get_a2a_manager().spouse(slug)
        if spouse:
            found[slug] = spouse
    return found


def _loves(living: list[Body]) -> set[tuple[str, str]]:
    found = set()
    for body in living:
        with agents.use(body.slug):
            found |= {(body.slug, r["other"]) for r in relationships.all_rows()
                      if (r.get("romance") or 0) >= IN_LOVE}  # fmt: skip
    return found


def romances(round_no: int) -> None:
    """Loves nobody has been told of are secrets. Someone who is with the two may notice."""
    living, couples = bodies.living(), _partners()
    loves, at = _loves(living), {b.slug: b for b in living}
    seed = world_state.get_int("seed", 7)
    for a, b in sorted(loves):
        if couples.get(a) == b or b not in at:
            continue
        both = (b, a) in loves
        if both and b < a:
            continue  # one story for the two of them
        source = f"love:{a}:{b}"
        if not rumours.exists(source):
            text = f"{_first(a)} is in love with {_first(b)}"
            if both:
                text = f"{_first(a)} and {_first(b)} are secretly seeing each other"
            cheats = a if a in couples else b if both and b in couples else None
            if cheats:
                text += f", behind {_first(couples[cheats])}'s back"
            found = rumours.add(cheats or a, text + ".", source, round_no, secret=True,
                                trait="honest" if cheats else "", sign=-1 if cheats else 0,
                                weight=20 if cheats else 0)  # fmt: skip
            _seen(found, {a, b} if both else {a}, round_no)
        if at[a].place != at[b].place or at[a].status != "awake" or at[b].status != "awake":
            continue
        story = next(r for r in rumours.known_by(a) if r["source"] == source)
        knows = rumours.learnt(story["id"])
        for body in bodies.at_place(at[a].place):
            if body.slug in knows | {a, b} or body.status != "awake":
                continue
            if seeded.chance(seed, round_no, _NOTICE, "love", a, b, body.slug):
                rumours.add_hop(story["id"], body.slug, round_no)
                rumours.touch(story["id"], round_no)
