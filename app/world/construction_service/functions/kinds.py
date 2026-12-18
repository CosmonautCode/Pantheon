"""What each buildable place costs (doc 35 section 2): its size, the construction material and
parts it takes, the work hours, and the budget the Treasury sets aside. A destroyed place is
rebuilt at half the cost. Sizes are the usual ones of the editor (``map_service.place_kinds``)."""

from __future__ import annotations

from dataclasses import dataclass

from app import defaults
from app.world.economy_service import get_economy_manager
from app.world.map_service import get_map_manager
from app.world.village_service import get_village_manager

__all__ = ["Cost", "HOME", "buildable", "cost_of", "known", "room", "room_text"]

HOME = "home"


@dataclass(frozen=True)
class Cost:
    w: int
    h: int
    material: int
    parts: int
    hours: int
    budget: int

    def half(self) -> Cost:
        return Cost(self.w, self.h, max(1, self.material // 2), max(1, self.parts // 2),
                    max(4, self.hours // 2), self.budget // 2)  # fmt: skip


_TIERS = (  # (most tiles, material, parts, hours, budget)
    (12, 6, 4, 24, 350),
    (24, 10, 6, 40, 600),
    (999, 16, 10, 60, 900),
)
_FIXED = {HOME: Cost(3, 2, 4, 2, 12, 150), "fire_station": Cost(5, 4, 8, 6, 30, 450),
          "helipad": Cost(6, 5, 16, 10, 60, 900)}  # fmt: skip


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
    material, parts, hours, budget = next(t[1:] for t in _TIERS if w * h <= t[0])
    return Cost(w, h, material, parts, hours, budget)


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
