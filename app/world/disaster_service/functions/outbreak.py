"""The zombie outbreak (doc 35 section 4). Only the Overseer starts it, and only the Overseer
can cure it: a short, brutal run is the point.

- A bitten villager is infected and turns within the hour. There is no cure (medics and medicine
  do not help). The infected villager knows it.
- A zombie takes no model turns (the scheduler plays only the awake). Every other hour it walks
  to the loudest noise it hears (``noise.py``), else to the nearest place with villagers. It
  cannot get into a boarded-up home (``map_service`` boards).
- When a zombie is at a place, everyone there is told at once and reacts (``panic.py``); then it
  attacks someone who is still there (``attack``).
- One shot puts a zombie down. With bare hands it takes 3 hits (a punch or a shove), and each
  one risks a bite (30%). A shot does not.

State: ``world_state["outbreak"]`` {infected: {slug: round it turns}, zombies: {slug: hits}}.
"""

from __future__ import annotations

import json

from app.foundation.common_service import agents, seeded
from app.foundation.database_service.repositories import bodies, events, world_state
from app.world.disaster_service.functions import noise
from app.world.map_service import get_map_manager
from app.world.needs_service import get_needs_manager

__all__ = [
    "BITE", "HITS", "PUNCH_BITE", "TURN", "attack", "bite", "cure_all", "forget", "hit", "infected",
    "on_punch", "on_round", "shoot", "start", "state", "zombies", "zombies_at",
]  # fmt: skip

TURN, HITS, BITE, PUNCH_BITE = 1, 3, 0.5, 0.3  # the bitten turn within the hour


def state() -> dict:
    found = json.loads(world_state.get("outbreak") or "{}")
    return {"infected": found.get("infected", {}), "zombies": found.get("zombies", {})}


def _save(found: dict) -> None:
    world_state.set_value("outbreak", json.dumps(found))


def infected() -> dict[str, int]:
    return state()["infected"]


def zombies() -> dict[str, int]:
    return state()["zombies"]


def forget(slug: str) -> None:
    """``slug`` is no longer part of the outbreak (the Overseer struck them down)."""
    found = state()
    if slug in found["infected"] or slug in found["zombies"]:
        found["infected"].pop(slug, None)
        found["zombies"].pop(slug, None)
        _save(found)


def zombies_at(place: str) -> list[str]:
    turned = zombies()
    return [b.slug for b in bodies.at_place(place) if b.slug in turned] if turned else []


def _seed() -> int:
    return world_state.get_int("seed", 7)


def start(patient: str, round_no: int) -> None:
    """The Overseer: patient zero is bitten."""
    _infect(patient, round_no, by=None)
    events.append(round_no, "outbreak_started", actor="overseer", place=None,
                  text="A strange sickness has come to the island. People speak of bites.",
                  data={"reach": "village"})  # fmt: skip


def _infect(slug: str, round_no: int, by: str | None) -> None:
    found = state()
    if slug in found["infected"] or slug in found["zombies"]:
        return
    found["infected"][slug] = round_no + TURN
    _save(found)
    events.append(round_no, "bitten", actor=by or "overseer", target=slug, public=False,
                  text="You were bitten. You will turn within the hour. There is no cure. "
                  "Spend the time well.")  # fmt: skip


def bite(zombie: str, victim: str, round_no: int, chance: float = BITE) -> bool:
    body = bodies.get(victim)
    if body is None or body.is_dead or victim in zombies():
        return False
    if not seeded.chance(_seed(), round_no, chance, "bite", zombie, victim):
        return False
    _infect(victim, round_no, by=zombie)
    events.append(round_no, "zombie_bite", actor=zombie, target=victim, place=body.place,
                  text=f"{agents.name_of(zombie)} bit {body.first_name}!",
                  data={"reach": "village"})  # fmt: skip
    return True


def hit(zombie: str, by: str, round_no: int, strength: int = 1) -> bool:
    """A blow to a zombie. True when it goes down (``HITS`` punches, or one shot)."""
    found = state()
    if zombie not in found["zombies"]:
        return False
    found["zombies"][zombie] += strength
    down = found["zombies"][zombie] >= HITS
    if down:
        found["zombies"].pop(zombie)
    _save(found)
    if down:
        body = bodies.get(zombie)
        bodies.update(zombie, status="awake")  # so that death is recorded as for anyone
        get_needs_manager().die(bodies.get(zombie), round_no, "turned by the outbreak, put down")
        events.append(round_no, "zombie_down", actor=by, target=zombie, place=body.place,
                      text=f"{body.first_name} is put down for good.",
                      data={"reach": "village"})  # fmt: skip
    return down


def shoot(zombie: str, by: str, round_no: int) -> bool:
    """A shot puts a zombie down at once. It is heard across the island, with no risk of a bite."""
    body = bodies.get(zombie)
    if body is not None:
        who = "Soldiers" if by == "soldiers" else agents.name_of(by).split()[0]
        events.append(round_no, "zombie_shot", actor=by, target=zombie, place=body.place,
                      text=f"{who} shot the zombie {body.first_name}.")  # fmt: skip
    return hit(zombie, by, round_no, strength=HITS)


def on_punch(attacker: str, zombie: str, round_no: int) -> bool:
    """A punch or shove at a zombie: it counts as a hit, and it may bite back."""
    bitten = bite(zombie, attacker, round_no, PUNCH_BITE)
    hit(zombie, attacker, round_no)
    return bitten


def _turn(round_no: int) -> None:
    found = state()
    for slug, due in list(found["infected"].items()):
        body = bodies.get(slug)
        if body is None or body.is_dead:
            found["infected"].pop(slug)
            continue
        if round_no >= due:
            found["infected"].pop(slug)
            found["zombies"][slug] = 0
            bodies.update(slug, status="zombie", status_until=None)
            events.append(round_no, "turned", actor=slug, place=body.place,
                          text=f"{body.name} has turned. Their eyes are empty.",
                          data={"reach": "village"})  # fmt: skip
    _save(found)


def _target(zombie, round_no: int) -> str:
    maps = get_map_manager()
    if maps.boarded(zombie.place):
        return zombie.place  # it turned behind the boards: it is shut in too
    for place, _score in noise.heard(zombie.place, round_no):
        if not maps.boarded(place):
            return place
    living = {b.place for b in bodies.all_bodies() if b.status not in ("dead", "zombie", "away")
              and not maps.boarded(b.place)}  # fmt: skip
    if not living:
        return zombie.place
    return min(sorted(living), key=lambda p: maps.distance(zombie.place, p))


def on_round(round_no: int) -> None:
    """The infected turn, and the zombies shamble on (a move every other hour)."""
    _turn(round_no)
    if round_no % 2:
        return
    for slug in list(zombies()):
        zombie = bodies.get(slug)
        if zombie is not None and not zombie.is_dead:
            bodies.update(slug, place=_target(zombie, round_no))


def attack(round_no: int) -> list[str]:
    """Each zombie goes for one villager still at its place. Returns who was bitten."""
    bitten = []
    for slug in list(zombies()):
        zombie = bodies.get(slug)
        turned = zombies()
        prey = sorted(b.slug for b in bodies.at_place(zombie.place)
                      if b.slug not in turned and not b.is_dead)  # fmt: skip
        if prey:
            pick = seeded.rng(_seed(), round_no, "prey", slug).choice(prey)
            if bite(slug, pick, round_no):
                bitten.append(pick)
    return bitten


def cure_all(round_no: int) -> int:
    """The Overseer's cure: every zombie and every infected villager is themselves again."""
    found = state()
    count = len(found["zombies"]) + len(found["infected"])
    for slug in found["zombies"]:
        bodies.update(slug, status="awake", health=50)
    _save({"infected": {}, "zombies": {}})
    events.append(round_no, "outbreak_cured", actor="overseer", data={"reach": "village"},
                  text="The sickness lifts as suddenly as it came. The turned wake.")  # fmt: skip
    return count
