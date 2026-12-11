"""Mancia, an original long island (``data/mancia.txt``, drawn by ``scripts/make_mancia.py``) on
a 120 x 150 grid.

The town stands on the north shore of the deep east bay, with the Harbour's pier running south
into the bay. The houses line the main road south of town. The Farm's fields lie beside the
long straight strip in the north-east. The Statue of Themis is on the northern cape. The Graveyard
and the Black Market are west of town, past the reservoir.
"""

from __future__ import annotations

from pathlib import Path

from app.world.map_service.functions.map_common import build
from app.world.map_service.models.mapspec import MapSpec

__all__ = ["MANCIA", "MASK", "is_lake"]

MASK: tuple[str, ...] = tuple(
    (Path(__file__).resolve().parent.parent / "data" / "mancia.txt")
    .read_text(encoding="utf-8")
    .splitlines()
)
_W, _H = max(len(r) for r in MASK), len(MASK)


def _at(x: int, y: int) -> str:
    return MASK[y][x] if 0 <= y < _H and 0 <= x < len(MASK[y]) else "~"


def _land(x: int, y: int) -> bool:
    return _at(x, y) != "~"


def is_lake(x: int, y: int) -> bool:
    return _at(x, y) == "w"


MANCIA = MapSpec(
    key="mancia", label="Mancia (long island with an east bay)", width=_W, height=_H,
    places=build(
        # Houses: four rows west of the main road south of town, three more east of it.
        [(34 + 4 * c, 68) for c in range(4)] + [(34 + 4 * c, 72) for c in range(4)]
        + [(33 + 4 * c, 76) for c in range(4)] + [(33 + 4 * c, 80) for c in range(4)]
        + [(58, 67), (58, 71), (58, 75)],
        {"town_hall": (60, 45, 7, 3), "press": (69, 45, 5, 3), "cafe": (60, 50, 6, 3),
         "square": (68, 50, 9, 5), "market": (60, 56, 8, 3), "tavern": (70, 56, 6, 3),
         "bank": (60, 61, 5, 2), "port": (72, 61, 5, 2), "library": (48, 45, 6, 3),
         "workshop": (40, 45, 6, 3), "watch_house": (49, 53, 5, 3), "clinic": (49, 58, 6, 3),
         "park": (44, 64, 7, 2), "graveyard": (36, 52, 6, 3), "black_market": (32, 56, 3, 2),
         "farm": (66, 24, 8, 4), "terminal": (62, 5, 3, 2),
         "olive_grove": (66, 18, 8, 4)},
    ),
    is_land=_land, roads_y=(), roads_x=(), pier_length=6, tiles_per_minute=4,
    is_lake=is_lake, mask=MASK, pier_dir="down",
)  # fmt: skip
