"""The Overseer walking the island (point 7). The avatar stands at one place until it
leaves; there it can speak, give, bless, unsettle or heal. Everyone in earshot sees it, and
villagers can answer by speaking to "the Overseer".
"""

from __future__ import annotations

import json

from app.foundation.common_service import agents
from app.foundation.database_service.repositories import bodies, events, items, world_state
from app.world.economy_service import get_economy_manager
from app.world.map_service import get_map_manager
from app.world.village_service import get_village_manager

__all__ = ["ACTS", "act", "appear", "give", "leave", "move", "say", "where"]

OVERSEER = "overseer"
ACTS = {
    "bless": ({"mood": 15, "health": 5}, "touches {who}'s shoulder. Warmth spreads through them."),
    "heal": ({"health": 30, "energy": 10}, "lays a hand on {who}. Their pain fades."),
    "unsettle": ({"mood": -15}, "looks at {who} for a long moment. They feel uneasy."),
}


def where() -> str | None:
    found = json.loads(world_state.get("overseer_at") or "null")
    return found["place"] if found else None


def _round() -> int:
    return get_village_manager().current_round()


def _resolve(place: str) -> str:
    key = get_map_manager().resolve(place)
    if key is None:
        raise ValueError(f"no place called {place}")
    return key


def _here(villager: str | None) -> str | None:
    if not villager:
        return None
    slug = agents.slug_for(villager)
    body = bodies.get(slug) if slug else None
    if body is None or body.place != where():
        raise ValueError(f"{villager} is not where you stand")
    if body.is_dead:
        raise ValueError(f"{body.first_name} is dead: death is final, not even you can undo it")
    return slug


def appear(place: str, text: str | None) -> int:
    key = _resolve(place)
    world_state.set_value("overseer_at", json.dumps({"place": key}))
    line = " ".join((text or "").split())[:400]
    said = f' It says: "{line}"' if line else ""
    name = get_map_manager().place(key).name
    return events.append(
        _round(),
        "overseer_appeared",
        actor=OVERSEER,
        place=key,
        text=f"A figure in shimmering light appears at {name}.{said}",
        data={"line": line, "to": key},
    )


def move(place: str) -> int:
    if where() is None:
        return appear(place, None)
    key = _resolve(place)
    world_state.set_value("overseer_at", json.dumps({"place": key}))
    name = get_map_manager().place(key).name
    return events.append(
        _round(),
        "overseer_moved",
        actor=OVERSEER,
        place=key,
        text=f"The shimmering figure walks to {name}.",
        data={"to": key},
    )


def leave() -> int:
    place = where()
    world_state.set_value("overseer_at", "null")
    return events.append(
        _round(),
        "overseer_left",
        actor=OVERSEER,
        place=place,
        text="The shimmering figure fades away.",
    )


def say(text: str, villager: str | None = None) -> int:
    if where() is None:
        raise ValueError("appear somewhere first")
    target = _here(villager)
    line = " ".join(text.split())[:400]
    to = f" to {agents.name_of(target).split()[0]}" if target else ""
    return events.append(
        _round(),
        "said",
        actor=OVERSEER,
        target=target,
        place=where(),
        text=f'The shimmering figure{to}: "{line}"',
        data={"line": line},
    )


def give(villager: str, item: str | None, cash: int) -> int:
    target = _here(villager)
    if cash > 0:
        get_economy_manager().pay("mainland", target, cash, "A gift from the shimmering figure")
    if item:
        items.add(item, target)
    what = " and ".join(
        p for p in (f"€{cash}" if cash > 0 else "", f"a {item}" if item else "") if p
    )
    return events.append(
        _round(),
        "gave",
        actor=OVERSEER,
        target=target,
        place=where(),
        text=f"The shimmering figure gave {agents.name_of(target).split()[0]} {what}.",
    )


def act(kind: str, villager: str) -> int:
    if kind not in ACTS:
        raise ValueError(f"act must be one of {', '.join(ACTS)}")
    target = _here(villager)
    effects, words = ACTS[kind]
    bodies.add_stats(target, **effects)
    who = agents.name_of(target).split()[0]
    return events.append(
        _round(),
        f"overseer_{kind}",
        actor=OVERSEER,
        target=target,
        place=where(),
        text="The shimmering figure " + words.format(who=who),
    )
