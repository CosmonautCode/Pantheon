"""Random fires (doc 35): one roll a day, at a seeded hour, with ``FIRE_CHANCE`` (10% a day,
doubled in a heatwave). When it hits, a building is chosen by weight: kitchens (the Kettle, the
Anchor and the houses) count double. Older saves have ``FIRE_CHANCE`` pinned to 0."""

from __future__ import annotations

from app import defaults
from app.foundation.common_service import seeded, village_time
from app.world.disaster_service.functions import fire
from app.world.map_service import get_map_manager

__all__ = ["KITCHENS", "roll"]

KITCHENS = frozenset({"cafe", "tavern"})


def _weight(place) -> int:
    return 2 if place.key in KITCHENS or place.kind == "home" else 1


def roll(round_no: int, weather: str, seed: int) -> str | None:
    """Start the day's random fire, if this is its hour and the roll hits. Returns the place."""
    chance = float(defaults.FIRE_CHANCE) * (2 if weather == "heatwave" else 1)
    if chance <= 0:
        return None
    day = village_time.day_of(round_no)
    if village_time.hour_of(round_no) != seeded.rng(seed, day, "fire_hour").randrange(24):
        return None
    if not seeded.chance(seed, day, chance, "fire_roll"):
        return None
    burning = fire.burning()
    places = [
        p for p in get_map_manager().places() if p.key not in burning and fire.can_burn(p.key)
    ]
    if not places:
        return None
    rng = seeded.rng(seed, day, "fire_place")
    pick = rng.choices(places, weights=[_weight(p) for p in places])[0]
    fire.start(pick.key, 10, round_no, "chance")
    return pick.key
