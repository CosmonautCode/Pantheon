"""Needs change every village hour (doc 04 table), then the effects apply.

``tick_all`` runs at the start of each round for every body. Each body keeps ``needs_round``,
so an hour is never counted twice.
"""

from __future__ import annotations

from app import defaults
from app.foundation.common_service import seeded, village_time
from app.foundation.database_service.models import AWAY, Body
from app.foundation.database_service.repositories import bodies, events, world_state
from app.world.map_service import get_map_manager
from app.world.needs_service.functions import cold, collapse, needs_rules
from app.world.village_service import get_village_manager

__all__ = ["SPREAD", "hour_deltas", "spread_sickness", "tick", "tick_all"]

SPREAD = 0.1


_OUTDOOR = {"square", "market", "farm", "park", "port"}
WEATHER_EFFECTS = {  # per awake hour outdoors (a heatwave is felt everywhere)
    "rain": {"mood": -1}, "storm": {"mood": -2, "energy": -1},
    "heatwave": {"energy": -1, "fullness": -1}, "fog": {"mood": -1},
    "clear": {"mood": 1},
}  # fmt: skip


def conditions_of(place: str) -> int:
    return get_village_manager().condition(place)


def hour_deltas(body: Body, round_no: int, weather: str = "clear") -> dict[str, int]:
    """What one hour does to a body (before collapse checks)."""
    night = village_time.is_night(round_no)
    asleep = body.status == "asleep"
    at_home = body.place == body.home_place
    hunger = defaults.HUNGER
    resting = asleep or body.status == "unconscious"  # a faint burns food like sleep
    deltas = {"fullness": -int(hunger["asleep" if resting else "awake"]),
              "social": 0 if asleep else -2}  # fmt: skip
    if asleep:
        snug = at_home and body.home > 0 and conditions_of(body.home_place) >= defaults.DAMP_HOUSE
        deltas["energy"] = 12 if snug else 6  # a damaged house sleeps like anywhere else
        deltas["health"] = 3 if at_home else 1
    elif body.status == "unconscious":
        deltas["energy"] = defaults.BED_REST if body.place == "clinic" else defaults.FAINT_REST
    else:
        deltas["energy"] = -5 if night else -3
    deltas["mood"] = 2 if body.mood < 50 else (-2 if body.mood > 50 else 0)
    harm = 0
    if body.fullness <= 0:
        harm -= 3
    if body.sick:
        harm -= 2
    if body.social < 20:
        deltas["mood"] -= 2
    if bodies.dead_at(body.place):
        deltas["mood"] -= 2  # an unburied body lies here (doc 24, D3)
    if body.status == "awake" and (body.place in _OUTDOOR or weather == "heatwave"):
        for stat, change in WEATHER_EFFECTS.get(weather, {}).items():
            deltas[stat] = deltas.get(stat, 0) + change
    lingering = body.place_since is not None and round_no - body.place_since >= 3
    if lingering and not asleep and not at_home:
        deltas["mood"] -= 1  # restless: three hours in one place
    deltas["health"] = deltas.get("health", 0) + harm
    for stat, change in cold.deltas(body, round_no, weather).items():  # plan 39
        deltas[stat] = deltas.get(stat, 0) + change
    return deltas


def _wake(body: Body, round_no: int) -> None:
    hour = village_time.hour_of(round_no)
    if body.status == "asleep" and (body.energy >= 100 or (hour >= 7 and body.energy >= 70)):
        bodies.update(body.slug, status="awake", status_until=None)
        events.append(round_no, "woke", actor=body.slug, place=body.place,
                      text=f"{body.name} woke up.")  # fmt: skip
    elif body.status == "unconscious" and body.status_until is None:
        if body.energy >= needs_rules.get()["faint_wake"]:  # a faint ends on energy, not time
            bodies.update(body.slug, status="awake")
            events.append(round_no, "woke", actor=body.slug, place=body.place,
                          text=f"{body.name} came round.")  # fmt: skip
    elif body.status in ("unconscious", "detained") and (body.status_until or 0) <= round_no:
        bodies.update(body.slug, status="awake", status_until=None)
        events.append(round_no, "woke" if body.status == "unconscious" else "released",
                      actor=body.slug, place=body.place,
                      text=f"{body.name} is up again.")  # fmt: skip


def tick(body: Body, round_no: int) -> Body:
    for hour in range(body.needs_round, round_no):
        if body.is_dead:
            break
        weather = get_map_manager().weather(world_state.get_int("seed", 7), hour)
        body = bodies.add_stats(body.slug, **hour_deltas(body, hour, weather))
        since = body.zero_energy_since
        if body.energy <= 0 and since is None:
            bodies.update(body.slug, zero_energy_since=hour)
        elif body.energy > 0 and since is not None:
            bodies.update(body.slug, zero_energy_since=None)
        if since is not None and hour - since >= defaults.ZERO_ENERGY_FADE:
            collapse.die(body, hour, "48 hours without energy")
        elif body.health <= 0:
            collapse.die(body, hour, "the cold" if body.warmth <= 0 else "their health gave out")
        elif body.energy <= 0 and body.status == "awake":
            collapse.faint(body, hour)
        if cold.ill(body, hour):
            bodies.update(body.slug, sick=True)
        body = bodies.get(body.slug) or body
    cold.warn(body, round_no)
    bodies.update(body.slug, needs_round=round_no)
    body = bodies.get(body.slug) or body
    _wake(body, round_no)
    return bodies.get(body.slug) or body


def spread_sickness(round_no: int, seed: int) -> list[str]:
    """Each awake villager sharing a place with a sick one catches it at 10% per hour."""
    living = bodies.living()
    sick_places = {b.place for b in living if b.sick}
    caught = []
    for body in living:
        if body.sick or body.place not in sick_places or body.status == "asleep":
            continue
        if seeded.chance(seed, round_no, SPREAD, "sick", body.slug):
            bodies.update(body.slug, sick=True)
            caught.append(body.slug)
    return caught


def tick_all(round_no: int) -> list[Body]:
    spread_sickness(round_no, world_state.get_int("seed", 7))
    # The user's villager does not get hungry or tired while away from the island (plan 27).
    return [tick(b, round_no) for b in bodies.all_bodies()
            if not b.is_dead and b.status not in (AWAY, "zombie")]  # doc 35: no needs  # fmt: skip
