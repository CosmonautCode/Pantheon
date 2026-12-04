"""Lemnos (96 x 66), traced from an old map of the island: the round western half around
Myrina, the long north-eastern arm to Cape Plaka, the deep Moudros bay in the south with
the southern peninsula, and the lakes Alyki and Chortarolimni (by Romano).

The coast is a polygon in the source map's pixels, scaled onto the grid.
"""

from __future__ import annotations

import math

from app.world.map_service.functions.map_common import build
from app.world.map_service.models.mapspec import MapSpec

__all__ = ["LEMNOS", "is_lake"]

# The coastline, clockwise from the north-west cape, in source-map pixels (900 x 778).
_COAST = (
    (60, 200), (120, 175), (200, 165), (260, 150), (320, 170), (380, 168), (440, 155),
    (470, 190), (478, 250), (520, 272), (562, 262), (600, 236), (642, 205), (690, 150),
    (740, 110), (800, 80), (852, 88), (846, 142), (830, 200), (818, 252), (780, 300),
    (748, 346), (722, 400), (692, 436), (708, 472), (692, 512), (702, 560), (722, 602),
    (706, 640), (680, 668), (640, 692), (580, 692), (540, 662), (520, 612), (508, 560),
    (504, 500), (496, 432), (470, 400), (440, 398), (410, 420), (398, 446), (410, 482),
    (426, 522), (450, 562), (470, 610), (470, 655), (458, 672), (420, 656), (380, 632),
    (332, 602), (300, 566), (284, 530), (250, 540), (200, 556), (140, 592), (96, 582),
    (86, 540), (110, 480), (90, 420), (74, 380), (86, 330), (64, 270),
)  # fmt: skip
_LAKES = ((712, 300, 26), (632, 414, 20))  # centre x, centre y, radius, in source pixels
_X0, _Y0, _SX, _SY = 40, 60, 830 / 96, 650 / 66  # source pixels per tile


def _src(x: int, y: int) -> tuple[float, float]:
    return _X0 + (x + 0.5) * _SX, _Y0 + (y + 0.5) * _SY


def _inside(px: float, py: float) -> bool:
    found, n = False, len(_COAST)
    for i in range(n):
        (x1, y1), (x2, y2) = _COAST[i], _COAST[(i + 1) % n]
        if (y1 > py) != (y2 > py) and px < (x2 - x1) * (py - y1) / (y2 - y1) + x1:
            found = not found
    return found


def is_lake(x: int, y: int) -> bool:
    px, py = _src(x, y)
    return any(math.hypot(px - cx, py - cy) <= r for cx, cy, r in _LAKES)


def _land(x: int, y: int) -> bool:
    return _inside(*_src(x, y))


LEMNOS = MapSpec(
    key="lemnos", label="Lemnos (traced from the island's map)", width=96, height=66,
    places=build(
        [(7 + 5 * c, 22 + 5 * r) for r in range(2) for c in range(5)],
        {"press": (8, 14, 5, 3), "watch_house": (16, 14, 5, 3), "town_hall": (28, 13, 7, 3),
         "cafe": (8, 38, 6, 3), "square": (18, 35, 9, 5), "market": (18, 43, 9, 3),
         "farm": (34, 22, 10, 4), "clinic": (37, 29, 6, 3), "port": (43, 31, 7, 2),
         "library": (58, 22, 6, 3), "workshop": (60, 40, 7, 3), "park": (34, 52, 6, 2),
         "terminal": (84, 5, 4, 3)},
    ),
    is_land=_land, roads_y=(20, 33, 47), roads_x=(16, 32, 56, 70), pier_length=6,
    tiles_per_minute=3, is_lake=is_lake,
)  # fmt: skip
