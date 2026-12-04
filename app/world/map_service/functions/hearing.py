"""Who hears and sees what (doc 02 space rules)."""

from __future__ import annotations

import math

from app.world.map_service.functions import places

__all__ = ["OUTDOOR_HEARING", "SHOUT_REACH", "hearing_places", "shout_places"]

OUTDOOR_HEARING = 6  # tiles
SHOUT_REACH = 14


def _gap(a: places.Place, b: places.Place) -> float:
    (ax, ay), (bx, by) = a.door, b.door
    return math.hypot(ax - bx, ay - by)


def hearing_places(key: str) -> set[str]:
    """Places whose people hear normal speech said at ``key``.

    Indoors: only the same place. Outdoors: also other outdoor places within 6 tiles.
    """
    here = places.PLACES[key]
    if here.indoor:
        return {key}
    return {key} | {
        p.key for p in places.PLACES.values()
        if not p.indoor and _gap(here, p) <= OUTDOOR_HEARING
    }  # fmt: skip


def shout_places(key: str) -> set[str]:
    """A shout (``speak_to_all``) reaches the place and every place near it, indoor or not."""
    here = places.PLACES[key]
    return {key} | {p.key for p in places.PLACES.values() if _gap(here, p) <= SHOUT_REACH}
