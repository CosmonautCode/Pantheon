"""Each hour: how near everyone is, what came true, what can never come true, and who is in whose
way. And the words a villager reads about it each turn.
"""

from __future__ import annotations

import itertools

from app.foundation.common_service import agents
from app.foundation.database_service.repositories import ambitions, bodies, events
from app.mind.memory_service import get_memory_manager
from app.sim.ambition_service.functions import choose, kinds

__all__ = ["clashes", "line", "on_round", "todo", "view"]

REACHED_MOOD, LOST_MOOD = 20, -15
_STEPS = {
    "wealth": "Sell what you make, work paid shifts, and save at the Bank.",
    "escape": "Put money aside. You can leave by the morning boat or a helicopter.",
    "friend": "Spend time with them, help them, and keep your word to them.",
    "rival": "Be seen doing good, and keep your own name clean.",
    "mastery": "Study it at the Library, or take lessons. Work teaches it slowly.",
    "legacy": "Propose it at the Government Hall, win votes, and lend a hand.",
    "place": "Work there, get on with whoever runs it, and be ready to take it over.",
}
_VIEW = ("rank", "kind", "status", "progress", "why", "since_round", "ended_round")


def _want(row: dict) -> kinds.Want:
    return kinds.Want(row["kind"], row["target"], row["amount"], row["why"])


def _first(slug: str) -> str:
    return agents.name_of(slug).split()[0]


def _in_the_way(slug: str, want: kinds.Want) -> str:
    """Who wants the same thing, or wants to beat this villager too."""
    others = [a for a in ambitions.open_() if a["rank"] == 0 and a["slug"] != slug]
    if want.kind in kinds.EXCLUSIVE:
        same = [_first(a["slug"]) for a in others
                if (a["kind"], a["target"]) == (want.kind, want.target)]  # fmt: skip
        return f" {' and '.join(same[:2])} wants the same." if same else ""
    if want.kind == "rival" and any(
        (a["slug"], a["kind"], a["target"]) == (want.target, "rival", slug) for a in others
    ):
        return f" {_first(want.target)} wants to beat you too."
    return ""


def clashes() -> list[tuple[str, str]]:
    """Pairs of villagers who want the same thing, or who each want to beat the other."""
    wants = {a["slug"]: (a["kind"], a["target"]) for a in ambitions.open_() if a["rank"] == 0}
    found = []
    for a, b in itertools.combinations(sorted(wants), 2):
        same = wants[a] == wants[b] and wants[a][0] in kinds.EXCLUSIVE
        if same or (wants[a] == ("rival", b) and wants[b] == ("rival", a)):
            found.append((a, b))
    return found


def line(slug: str) -> str:
    """The ambition as one line of who the villager is."""
    row = next((a for a in ambitions.open_(slug) if a["rank"] == 0), None)
    if row is None:
        return ""
    want = _want(row)
    why = f", because {want.why}" if want.why else ""
    return (f"What you want most is to {kinds.say(want)}{why}. You are {row['progress']}% of the "
            f"way.{_in_the_way(slug, want)}")  # fmt: skip


def _step(want: kinds.Want) -> str:
    if want.kind == "office":
        how = "stand when an election opens" if want.target == "governor" else "ask the governor"
        return f"Win people over, and {how}."
    if want.kind == "marry":
        return f"Be close to {_first(want.target)}, and ask when you are both sure."
    return _STEPS[want.kind]


def todo(slug: str) -> list[str]:
    found = ambitions.open_(slug)
    lines = [f"Toward what you want most: {_step(_want(a))}" for a in found if a["rank"] == 0]
    lines += [f"This week you want to {kinds.say(_want(a))} ({a['progress']}%)."
              for a in found if a["rank"] == 1]  # fmt: skip
    return lines


async def _finish(row: dict, why: str | None, round_no: int) -> None:
    """End an ambition or a goal: lost for the reason ``why``, else reached."""
    slug, want, status = row["slug"], _want(row), "lost" if why else "reached"
    what = kinds.say(want)
    ambitions.end(row["id"], status, round_no)
    note = f"I wanted to {what}, and it came true."
    if why:
        note = f"I wanted to {what}, but it cannot come true: {why}."
    with agents.use(slug):
        await get_memory_manager().remember(note, round=round_no, kind="milestone")
    if row["rank"] != 0:
        return
    bodies.add_stats(slug, mood=LOST_MOOD if why else REACHED_MOOD)
    data = {"ambition": row["id"]}
    if not why and want.kind not in kinds.PRIVATE:
        news = f"{agents.name_of(slug)} has done what they always wanted: to {what}."
        body = bodies.get(slug)  # where it came true: the recap and the Chronicle show it there
        events.append(round_no, "ambition_reached", actor=slug, place=body.place if body else None,
                      text=news, data={**data, "reach": "village"})  # fmt: skip
        return
    text = f"You have done what you always wanted: to {what}."
    if why:
        text = f"What you wanted most, to {what}, cannot come true now: {why}."
    events.append(round_no, f"ambition_{status}", actor=slug, target=slug, public=False, text=text,
                  data=data)  # fmt: skip


async def on_round(round_no: int) -> None:
    everyone = {b.slug: b for b in bodies.all_bodies() if not agents.is_player(b.slug)}
    for slug, body in everyone.items():
        if not body.is_dead and slug in agents.slugs():
            choose.seed(slug, round_no)
    for row in ambitions.open_():
        body, want = everyone.get(row["slug"]), _want(row)
        if body is None or body.is_dead:
            ambitions.end(row["id"], "lost", round_no)
            continue
        now = kinds.progress(row["slug"], want)
        if now != row["progress"]:
            ambitions.set_progress(row["id"], now)
        if body.status == "away":  # they left the island: whoever had the money got away
            if want.kind == "escape" and now >= 95:
                ambitions.end(row["id"], "reached", round_no)
            continue
        why = kinds.lost(row["slug"], want)
        if why or now >= 100:
            await _finish(row, why, round_no)


def view(slug: str) -> list[dict]:
    """For the Desk and the villager card: open ones first, then what became of the others."""
    rows = sorted(ambitions.of(slug), key=lambda a: (a["status"] != "open", a["rank"], -a["id"]))
    return [{**{key: a[key] for key in _VIEW}, "text": kinds.say(_want(a))} for a in rows[:8]]
