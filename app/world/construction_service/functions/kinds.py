"""What each buildable place costs (doc 35 section 2): its size, the construction material and
parts it takes, and the work hours. A destroyed place is rebuilt at half the cost. Sizes are the
usual ones of the editor (``map_service.place_kinds``).

The budget is what the work really costs (the user's rule of 2026-12-23): the materials at the
Market price, and every work hour at the builders' and the foreman's wages, which the proposal
sets. The foreman's hour counts one and a half, so the budget covers the dearer of the two."""

from __future__ import annotations

import math
from dataclasses import dataclass

from app import defaults
from app.world.economy_service import get_economy_manager
from app.world.map_service import get_map_manager
from app.world.village_service import get_village_manager

__all__ = [
    "FOREMAN", "Cost", "HOME", "MIN_WAGE", "PRICES", "budget", "buildable", "cost_of",
    "foreman_wage", "hourly", "known", "room", "room_text",
]  # fmt: skip

HOME = "home"
PRICES = {"construction_material": 4, "parts": 3}  # what a delivery is paid (the Market price)
MIN_WAGE = 14  # a builder's daily wage at least
FOREMAN = 1.5  # a foreman's hour counts this many; their wage is this much more by default


@dataclass(frozen=True)
class Cost:
    w: int
    h: int
    material: int
    parts: int
    hours: int

    def half(self) -> Cost:
        return Cost(self.w, self.h, max(1, self.material // 2), max(1, self.parts // 2),
                    max(4, self.hours // 2))  # fmt: skip


_TIERS = (  # (most tiles, material, parts, hours)
    (12, 6, 4, 24),
    (24, 10, 6, 40),
    (999, 16, 10, 60),
)
_FIXED = {HOME: Cost(3, 2, 4, 2, 12), "fire_station": Cost(5, 4, 8, 6, 30),
          "helipad": Cost(6, 5, 16, 10, 60)}  # fmt: skip


def hourly(daily: int) -> int:
    """An hour's pay from a daily wage (an 8-hour day)."""
    return max(1, math.ceil(daily / 8))


def foreman_wage(wage: int, asked: int | None = None) -> int:
    """The foreman's daily wage: as proposed, else one and a half times the builders'."""
    return max(MIN_WAGE, int(asked)) if asked else round(wage * FOREMAN)


def budget(cost: Cost, wage: int, foreman: int, stored: dict[str, int] | None = None) -> int:
    """What the Treasury sets aside: the materials not already in the Government Hall's store
    (``stored``) at the Market price, and every work hour at the dearer of the two wages."""
    stored = stored or {}
    materials = sum(max(0, need - stored.get(k, 0)) * PRICES[k]
                    for k, need in (("construction_material", cost.material),
                                    ("parts", cost.parts)))  # fmt: skip
    per_hour = max(hourly(wage), hourly(foreman) / FOREMAN)
    return materials + math.ceil(cost.hours * per_hour)


def known() -> dict[str, dict]:
    """Every kind of place the village may build, with its usual size."""
    return {k["key"]: k for k in get_map_manager().place_kinds()}


def cost_of(kind: str) -> Cost | None:
    if kind in _FIXED:
        return _FIXED[kind]
    found = known().get(kind)
    if found is None:
        return None
    w, h = found["w"], found["h"]
    material, parts, hours = next(t[1:] for t in _TIERS if w * h <= t[0])
    return Cost(w, h, material, parts, hours)


def buildable() -> list[dict]:
    """Every kind that can be built now: missing places, ruins (rebuilt) and a house."""
    maps, village = get_map_manager(), get_village_manager()
    home = _FIXED[HOME]
    found = [{"key": HOME, "name": "a new house", "rebuild": False, "w": home.w, "h": home.h}]
    for key, kind in known().items():
        standing = maps.exists(key)
        if standing and not village.destroyed(key):
            continue
        size = cost_of(key)
        found.append({"key": key, "name": kind["name"], "rebuild": standing, "w": size.w,
                      "h": size.h})  # fmt: skip
    return found


def room() -> int:
    """What the Treasury may set aside for new buildings: all it holds above the reserve (the
    user's rule of 2026-12-18: building must not empty the Treasury)."""
    return max(0, get_economy_manager().treasury() - int(defaults.PUBLIC_WORKS_RESERVE))


def room_text() -> str:
    held = get_economy_manager().treasury()
    return (
        f"The Treasury holds €{held} and keeps €{defaults.PUBLIC_WORKS_RESERVE} in reserve, "
        f"so it can set aside €{room()} for building now."
    )
