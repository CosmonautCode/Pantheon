"""Fire (doc 35, section 3). A burning building has a fire level, 1 to 100.

Each round (an hour), not each action: the fire grows (slower in rain, faster in a storm or a
heatwave), burns the building's condition (a fifth of the level an hour, with no wear floor),
scorches whoever stands at it, and at 70 or more may spread to a building within 2 tiles. When
the building reaches condition 0 it is destroyed and burnt, and the fire goes out. Villagers
throw buckets of water to bring the level down (``fire_tools.py``).

State: ``world_state["fires"]`` {place: level} and ``world_state["burnt"]`` {place: round}.
"""

from __future__ import annotations

import json

from app.foundation.common_service import seeded
from app.foundation.database_service.repositories import bodies, events, world_state
from app.world.disaster_service.functions import insurance
from app.world.map_service import get_map_manager
from app.world.needs_service import get_needs_manager
from app.world.village_service import get_village_manager

__all__ = [
    "BASE_GROWTH", "GROWTH", "SPREAD_AT", "burning", "burnt", "can_burn", "clear_burnt", "douse",
    "level", "near", "neighbours", "on_round", "start", "stop",
]  # fmt: skip

BASE_GROWTH = 8
GROWTH = {"rain": 4, "storm": 14, "heatwave": 14}
SPREAD_AT, SPREAD_CHANCE, SPREAD_TILES = 70, 0.25, 2


def burning() -> dict[str, int]:
    return json.loads(world_state.get("fires") or "{}")


def _save(found: dict[str, int]) -> None:
    world_state.set_value("fires", json.dumps(found))


def burnt() -> dict[str, int]:
    return json.loads(world_state.get("burnt") or "{}")


def clear_burnt(place: str) -> None:
    """A rebuilt place is no longer burnt."""
    found = burnt()
    found.pop(place, None)
    world_state.set_value("burnt", json.dumps(found))


def level(place: str) -> int:
    return int(burning().get(place, 0))


def can_burn(place: str) -> bool:
    """Only buildings burn (not the Market, the Square or the fields), and not ruins."""
    found = get_map_manager().place(place)
    return bool(found and found.indoor and not get_village_manager().destroyed(place))


def _gap(a, b) -> int:
    dx = max(0, a.x - (b.x + b.w), b.x - (a.x + a.w))
    dy = max(0, a.y - (b.y + b.h), b.y - (a.y + a.h))
    return max(dx, dy)


def neighbours(place: str, tiles: int = SPREAD_TILES) -> list[str]:
    """Buildings within ``tiles`` of ``place`` (edge to edge)."""
    maps = get_map_manager()
    here = maps.place(place)
    if here is None:
        return []
    return [p.key for p in maps.places() if p.key != place and _gap(here, p) <= tiles]


def near(place: str) -> list[str]:
    """The fires a villager at ``place`` can see and reach: its own, and any within 2 tiles."""
    found = burning()
    return [p for p in [place, *neighbours(place)] if p in found]


def start(place: str, amount: int, round_no: int, cause: str, actor: str | None = None) -> int:
    """Set ``place`` alight (or feed a fire already there). Returns the fire level."""
    if not can_burn(place):
        return 0
    found = burning()
    new = place not in found
    found[place] = max(found.get(place, 0), max(1, min(100, int(amount))))
    _save(found)
    if new:
        _remember(place, cause, actor)
        name = get_map_manager().place(place).name
        events.append(round_no, "fire_started", actor=actor or "fire", place=place,
                      text=f"Fire! {name.capitalize()} is burning.",
                      data={"level": found[place], "cause": cause})  # fmt: skip
    return found[place]


def _remember(place: str, cause: str, actor: str | None) -> None:
    """What insurance needs when the fire ends: the condition before it, and any arsonist."""
    meta = json.loads(world_state.get("fire_meta") or "{}")
    meta[place] = {"before": get_village_manager().condition(place),
                   "by": actor if cause == "arson" else None}  # fmt: skip
    world_state.set_value("fire_meta", json.dumps(meta))


def douse(place: str, amount: int) -> int:
    """Lower the fire by ``amount``. Returns what is left (0: out, but ``stop`` records it)."""
    found = burning()
    if place not in found:
        return 0
    found[place] = max(0, found[place] - amount)
    _save(found)
    return found[place]


def stop(place: str, round_no: int, why: str, actor: str | None = None) -> None:
    found = burning()
    if found.pop(place, None) is None:
        return
    _save(found)
    name = get_map_manager().place(place).name
    events.append(round_no, "fire_out", actor=actor or "fire", place=place,
                  text=f"The fire at {name} is out ({why}).",
                  data={"why": why, "reach": "village"})  # fmt: skip
    meta = json.loads(world_state.get("fire_meta") or "{}")
    started = meta.pop(place, None)
    world_state.set_value("fire_meta", json.dumps(meta))
    if started:
        after = get_village_manager().condition(place)
        insurance.claim(place, started["before"], after, round_no, started["by"])


def _scorch(place: str, amount: int, round_no: int) -> None:
    """Heat and smoke hurt everyone standing at a fire of 40 or more."""
    hurt = amount // 20
    if hurt <= 0:
        return
    needs = get_needs_manager()
    for body in bodies.at_place(place):
        if body.is_dead:
            continue
        bodies.add_stats(body.slug, health=-hurt)
        needs.die_if_spent(body.slug, round_no, "burned in a fire")


def _burn_out(place: str, round_no: int) -> None:
    found = burnt()
    found[place] = round_no
    world_state.set_value("burnt", json.dumps(found))
    name = get_map_manager().place(place).name
    events.append(round_no, "place_destroyed", actor="fire", place=place,
                  text=f"{name.capitalize()} has burned down. Only a blackened shell is left.",
                  data={"reach": "village", "cause": "fire"})  # fmt: skip
    stop(place, round_no, "nothing left to burn")


def on_round(round_no: int, weather: str, seed: int) -> list[str]:
    """One hour of every fire. Returns the places that burned down."""
    village, gone = get_village_manager(), []
    for place, amount in list(burning().items()):
        amount = min(100, amount + GROWTH.get(weather, BASE_GROWTH))
        found = burning()
        found[place] = amount
        _save(found)
        village.change_condition(place, -(amount // 5))
        _scorch(place, amount, round_no)
        if amount >= SPREAD_AT and seeded.chance(seed, round_no, SPREAD_CHANCE, "spread", place):
            targets = [p for p in neighbours(place) if p not in burning() and can_burn(p)]
            if targets:
                pick = seeded.rng(seed, round_no, "spread_to", place).choice(sorted(targets))
                start(pick, 10, round_no, "spread")
        if village.destroyed(place):
            _burn_out(place, round_no)
            gone.append(place)
    return gone
