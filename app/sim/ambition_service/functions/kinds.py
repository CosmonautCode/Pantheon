"""The kinds of ambition. Each is something the game can measure, so nobody chases what can never be
known to be reached: how a kind is said, whether it fits this world, and how far someone is.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.foundation.common_service import agents
from app.foundation.database_service.models import Body
from app.foundation.database_service.repositories import bodies, jobs, relationships, town
from app.mind.relationship_service import get_relationship_manager
from app.sim.a2a_service import get_a2a_manager
from app.world.construction_service import get_construction_manager
from app.world.economy_service import get_economy_manager
from app.world.map_service import get_map_manager
from app.world.work_service import get_work_manager

__all__ = ["EXCLUSIVE", "KINDS", "PRIVATE", "Want", "clean", "lost", "progress", "say"]

KINDS = {  # kind: (what the target is, the usual amount, what it means)
    "wealth": ("", 400, "have this many euros, in cash and savings"),
    "place": ("place", 0, "run a place: cafe, tavern, market, bank, press, workshop, ..."),
    "office": ("office", 0, "hold an office: governor, treasurer or constable"),
    "marry": ("villager", 0, "marry a villager"),
    "friend": ("villager", 80, "be true friends with a villager: trust and feeling this high"),
    "rival": ("villager", 0, "be better regarded in the village than a villager"),
    "mastery": ("skill", 3, "reach this level of a skill"),
    "legacy": ("building", 0, "see a building built that the island lacks"),
    "escape": ("", 400, "leave the island for good with this many euros"),
}
_OFFICES = {"governor": "mayor", "treasurer": "treasurer", "constable": "constable"}
EXCLUSIVE = frozenset({"place", "office", "marry"})  # only one villager can have it
PRIVATE = frozenset({"rival", "escape"})  # not for the newspaper
_LEAD = 10  # points of standing ahead of a rival


@dataclass(frozen=True)
class Want:
    kind: str
    target: str = ""
    amount: int = 0
    why: str = ""


def _money(body: Body) -> int:
    return body.credits + get_economy_manager().savings_of(body.slug)


def _regard(viewer: str, other: str) -> dict:
    with agents.use(viewer):
        return relationships.get(other) or {}


def _target(slug: str, what: str, text: str) -> str:
    """The target as the game names it. Raises ``ValueError`` when this world has no such thing."""
    if what == "villager":
        other = agents.slug_for(text) or ""
        body = bodies.get(other)
        if body is None or body.is_dead or other == slug:
            raise ValueError(f"nobody called {text}")
        return other
    if what == "place":
        place = get_map_manager().resolve(text) or ""
        if place not in get_work_manager().job_places() or not get_map_manager().exists(place):
            raise ValueError(f"nobody can run {text}")
        return place
    known = {
        "building": get_construction_manager().lacking,
        "office": lambda: _OFFICES,
        "skill": get_work_manager().skills,
    }
    name = text.removeprefix("the ").replace(" ", "_")
    if what and name not in known[what]():
        raise ValueError(f"no {what} called {text} to wish for")
    return name if what else ""


def clean(slug: str, kind: str, target: str, amount: int, why: str) -> Want:
    """A want that fits this world and this villager. Raises ``ValueError`` when it does not."""
    kind = kind.strip().lower()
    if kind not in KINDS:
        raise ValueError(f"unknown kind {kind}")
    what, usual, _ = KINDS[kind]
    amount = max(0, amount) or usual
    if what == "skill":
        amount = min(amount, 3)
    found = _target(slug, what, target.strip().lower())
    want = Want(kind, found, amount, " ".join(why.split()).rstrip(".")[:160])
    if progress(slug, want) >= 100:
        raise ValueError("they have it already")
    return want


def say(want: Want) -> str:
    """The want as words after "to": "run the Anchor"."""
    kind, target = want.kind, want.target
    if kind in ("marry", "friend", "rival"):
        name = agents.name_of(target).split()[0]
        return {"marry": f"marry {name}", "friend": f"be true friends with {name}",
                "rival": f"be better regarded than {name}"}[kind]  # fmt: skip
    if kind == "place":
        place = get_map_manager().place(target)
        return f"run {place.name if place else target}"
    return {
        "office": f"be the island's {target}",
        "mastery": f"master {target} (level {want.amount})",
        "legacy": f"see a {target.replace('_', ' ')} built on the island",
        "escape": f"leave the island for good with €{want.amount}",
        "wealth": f"have €{want.amount} saved up",
    }[kind]


def _share(part: float, whole: float) -> int:
    return max(0, min(100, int(100 * part / whole))) if whole else 0


def _legacy(kind: str) -> int:
    if get_map_manager().exists(kind):
        return 100
    found = [c for c in get_construction_manager().contracts()
             if c["kind"] == kind and c["status"] not in ("done", "cancelled")]  # fmt: skip
    if found:
        have, need = found[0]["have"]["hours"], found[0]["need"]["hours"]
        return 50 + _share(have, need) * 45 // 100
    voting = any(p["kind"] == "construction" and p["details"].get("build") == kind
                 for p in town.proposals(limit=20) if p["status"] == "open")  # fmt: skip
    return 25 if voting else 0


def _between(slug: str, want: Want) -> int:
    mine, theirs = _regard(slug, want.target), _regard(want.target, slug)
    if want.kind == "marry":
        if get_a2a_manager().spouse(slug) == want.target:
            return 100
        return min(95, (mine.get("romance", 0) + theirs.get("romance", 0)) // 2)
    low = min(row.get(key, 0) for row in (mine, theirs) for key in ("trust", "feeling"))
    return _share(low, want.amount)


def _rank(slug: str, want: Want) -> int:
    ranks = get_relationship_manager().all_standing()
    mine = ranks.get(slug, 50)
    if want.kind == "rival":
        return max(0, min(100, 50 + (mine - ranks.get(want.target, 50)) * 50 // _LEAD))
    if town.holder(_OFFICES[want.target]) == slug:
        return 100
    return min(60, mine // 2)  # what people think of them is half the way


def progress(slug: str, want: Want) -> int:
    """How near ``slug`` is, from 0 to 100."""
    body = bodies.get(slug)
    if body is None:
        return 0
    if want.kind == "wealth":
        return _share(_money(body), want.amount)
    if want.kind == "escape":  # having the money is not yet leaving
        return min(95, _share(_money(body), want.amount))
    if want.kind == "mastery":
        return _share(body.skill(want.target), want.amount)
    if want.kind == "legacy":
        return _legacy(want.target)
    if want.kind == "place":
        if jobs.keeper_of(want.target) == slug:
            return 100
        return 50 if (jobs.job_of(slug) or {}).get("place") == want.target else 0
    return _rank(slug, want) if want.kind in ("office", "rival") else _between(slug, want)


def lost(slug: str, want: Want) -> str | None:
    """Why it can never come true now, or ``None``."""
    if want.kind in ("marry", "friend", "rival"):
        other, name = bodies.get(want.target), agents.name_of(want.target).split()[0]
        if other is None or other.is_dead:
            return f"{name} is gone"
        married = get_a2a_manager().spouse(want.target)
        if want.kind == "marry" and married and married != slug:
            return f"{name} married {agents.name_of(married).split()[0]}"
    if want.kind == "place" and not get_map_manager().exists(want.target):
        return "the place is gone"
    return None
