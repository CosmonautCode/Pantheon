"""Cold (plan 39, feature 10): in winter a villager loses warmth outdoors and in unheated rooms. Low
warmth costs energy and mood, then brings illness, and at 0 the body gives out over many hours. They
read it in their own state from the first hour it matters, and the Clerk tells the village.
"""

from __future__ import annotations

from app.foundation.common_service import seeded, village_time
from app.foundation.database_service.models import Body
from app.foundation.database_service.repositories import events, items, world_state
from app.world.map_service import get_map_manager
from app.world.village_service import get_village_manager

__all__ = ["CHILLED", "FREEZING", "deltas", "describe", "in_the_warm", "ill", "warn"]

CHILLED, FREEZING = 35, 15
_BY_FIRE, _THAW = 25, 20  # warmth an hour: by a fire in winter, anywhere in other seasons
_INDOORS = -2  # a room without a fire
_OUT, _NIGHT, _SNOW, _STORM = -6, -4, -2, -5  # outdoors, and what makes it worse
_KILLS = -4  # health an hour at warmth 0: about a day from well to dead
_SICKENS = 0.05  # an hour below FREEZING


def in_the_warm(place: str, round_no: int) -> bool:
    found = get_map_manager().place(place)
    return bool(found and found.indoor) and get_village_manager().warm(place, round_no)


def _loss(body: Body, round_no: int, weather: str) -> int:
    place = get_map_manager().place(body.place)
    if place is not None and place.indoor:
        return _INDOORS
    loss = _OUT + (_NIGHT if village_time.is_night(round_no) else 0)
    loss += _STORM if weather == "storm" else _SNOW if weather == "snow" else 0
    return loss // 2 if items.count(body.slug, "coat") else loss


def deltas(body: Body, round_no: int, weather: str) -> dict[str, int]:
    """What an hour of cold, or of getting warm again, does to a body."""
    if not get_map_manager().is_winter(round_no):
        return {"warmth": _THAW} if body.warmth < 100 else {}
    if in_the_warm(body.place, round_no):
        return {"warmth": _BY_FIRE}
    found = {"warmth": _loss(body, round_no, weather)}
    if body.warmth < CHILLED and body.status == "awake":
        found |= {"energy": -1, "mood": -2}
    if body.warmth <= 0:
        found["health"] = _KILLS
    return found


def ill(body: Body, round_no: int) -> bool:
    """Whether this hour of bitter cold makes them sick."""
    return not body.sick and body.warmth < FREEZING and seeded.chance(
        world_state.get_int("seed", 7), round_no, _SICKENS, "cold", body.slug)  # fmt: skip


def describe(body: Body) -> str:
    """Only while it matters: nothing to read in summer."""
    if body.warmth >= 70:
        return ""
    if body.warmth >= CHILLED:
        return f" You are getting cold (warmth {body.warmth})."
    if body.warmth >= FREEZING:
        return f" You are chilled through (warmth {body.warmth}). Get indoors by a fire."
    return (f" YOU ARE FREEZING (warmth {body.warmth}): you will die of cold. Go now to a place "
            "with a fire, and eat something hot.")  # fmt: skip


def warn(body: Body, round_no: int) -> None:
    """The village hears that someone is freezing, once a day for each."""
    if body.warmth >= FREEZING or body.is_dead:
        return
    key = f"froze:{body.slug}"
    if round_no - world_state.get_int(key, -99) < 24:
        return
    world_state.set_value(key, round_no)
    place = get_map_manager().place(body.place)
    events.append(round_no, "freezing", actor="clerk", target=body.slug, place=body.place,
                  text=f"{body.name} is freezing at {place.name if place else 'the roadside'}. "
                  "They need a fire, a coat or a hot meal.", data={"reach": "village"})  # fmt: skip

