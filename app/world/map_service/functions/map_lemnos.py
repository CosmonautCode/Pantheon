"""Lemnos, traced from an OpenStreetMap drawing of the island (``data/lemnos.txt``, made by
``scripts/trace_svg.py``): its real coast, lakes and roads on a 150 x 124 grid.

The main town is Myrina, on the west coast, laid out round its Square; the Harbour is just south
of town, the houses stand in two groups (north of town and to its south-west), and the Statue
of Themis stands south-east of the Harbour. This layout is the "New Lemonos" map made in the
editor.
"""

from __future__ import annotations

from pathlib import Path

from app.world.map_service.functions.map_common import build
from app.world.map_service.models.mapspec import MapSpec

__all__ = ["LEMNOS", "MASK", "is_lake"]

MASK: tuple[str, ...] = tuple(
    (Path(__file__).resolve().parent.parent / "data" / "lemnos.txt")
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


LEMNOS = MapSpec(
    key="lemnos", label="Lemonos (a Greek island)", width=_W, height=_H,
    places=build(
        # Houses: in two groups, north of the town and to its south-west.
        [(28, 56), (52, 53), (38, 53), (43, 55), (45, 51), (21, 57), (39, 58), (53, 80), (14, 81),
         (57, 76), (18, 77), (25, 81), (24, 77), (20, 81), (18, 86), (24, 85), (25, 51), (32, 53),
         (34, 49)],
        {"cafe": (20, 71, 6, 3), "square": (29, 69, 10, 5), "market": (30, 77, 9, 3),
         "town_hall": (32, 63, 7, 3), "press": (41, 76, 5, 3), "watch_house": (39, 82, 5, 3),
         "clinic": (48, 68, 6, 3), "port": (36, 88, 5, 2), "library": (24, 61, 6, 3),
         "park": (54, 64, 7, 2), "farm": (50, 56, 10, 4), "workshop": (44, 62, 7, 3),
         "terminal": (53, 95, 3, 2), "bank": (17, 66, 5, 3), "tavern": (50, 74, 6, 3),
         "black_market": (77, 55, 3, 2), "graveyard": (62, 57, 6, 3),
         "olive_grove": (56, 50, 8, 4)},
    ),
    is_land=_land, roads_y=(), roads_x=(), pier_length=6, tiles_per_minute=4,
    is_lake=is_lake, mask=MASK, pier_dir="left",
)  # fmt: skip
