"""Lemnos-shaped island (64 x 44): a west and an east lobe joined at a narrow waist, a deep
bay to the north and the harbour bay to the south (like Moudros). Larger, with more variety.
"""

from __future__ import annotations

import math

from app.world.map_service.functions.map_common import build, wobble
from app.world.map_service.models.mapspec import MapSpec

__all__ = ["LEMNOS"]


def _blob(x: float, y: float, cx: float, cy: float, rx: float, ry: float) -> float:
    return (abs(x - cx) / rx) ** 2.6 + (abs(y - cy) / ry) ** 2.6


def _land(x: int, y: int) -> bool:
    px, py = x + 0.5, y + 0.5
    w = wobble(x, y)
    lobes = min(_blob(px, py, 18, 22, 16.5, 17), _blob(px, py, 46, 21, 16.5, 15)) + w
    north_bay = math.hypot(px - 32, py - 3) < 10.5 + 1.5 * math.sin(px * 0.6)
    south_bay = math.hypot((px - 33) * 0.9, py - 41) < 11.5 + 1.2 * math.cos(px * 0.5)
    return lobes <= 1.0 and not north_bay and not south_bay


LEMNOS = MapSpec(
    key="lemnos", label="Lemnos shape (larger, two lobes and two bays)", width=64, height=44,
    places=build(
        [(8 + c * 4, 12 + r * 4) for r in range(2) for c in range(5)],
        {"cafe": (7, 22, 7, 3), "square": (16, 22, 10, 5), "town_hall": (9, 6, 7, 3),
         "market": (6, 30, 9, 3), "farm": (6, 34, 10, 3), "park": (18, 28, 7, 3),
         "watch_house": (36, 22, 5, 4), "clinic": (34, 16, 6, 3), "port": (29, 27, 8, 2),
         "library": (40, 9, 6, 3), "press": (48, 9, 5, 3), "workshop": (44, 24, 7, 3),
         "terminal": (55, 13, 4, 3)},
    ),
    is_land=_land, roads_y=(11, 20, 29), roads_x=(15, 32, 42, 53), pier_length=5,
)  # fmt: skip
