"""Lemnos, traced from an OpenStreetMap drawing of the island (``data/lemnos.txt``, made by
``scripts/trace_svg.py``): its real coast, lakes and roads on a 150 x 124 grid.

The main town is Myrina, on the west coast, laid out round its Square; the Harbour is just south
of town, the houses stand in two groups (north of town and to its south-west), the Park lies to
the north-east with the Farm (wide, with a paddock) just north of it, and the Statue of Themis
stands south-east of the Harbour. The places and the roads are the user's "New Map Design", made
in the editor, and the user's "New Map Layout" of 2026-12-23: no Olive Grove, the bigger Farm
and the roads round it redrawn.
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
        [(28, 56), (47, 45), (38, 53), (43, 55), (45, 51), (21, 57), (39, 58), (50, 48),
         (14, 81), (41, 48), (18, 77), (25, 81), (24, 77), (20, 81), (18, 86), (24, 85),
         (25, 51), (32, 53), (34, 49)],
        {"cafe": (20, 71, 6, 3), "square": (33, 69, 10, 5), "market": (33, 76, 9, 3),
         "town_hall": (35, 63, 7, 3), "press": (44, 76, 5, 3), "watch_house": (52, 73, 5, 3),
         "clinic": (48, 68, 6, 3), "port": (36, 88, 5, 2), "library": (25, 61, 6, 3),
         "park": (56, 63, 7, 2), "farm": (59, 50, 14, 7), "workshop": (45, 62, 7, 3),
         "terminal": (53, 95, 3, 2), "bank": (26, 66, 5, 3), "tavern": (49, 56, 6, 3),
         "black_market": (77, 55, 3, 2), "graveyard": (51, 79, 6, 3)},
    ),
    is_land=_land, roads_y=(), roads_x=(), pier_length=6, tiles_per_minute=4,
    is_lake=is_lake, mask=MASK, pier_dir="left",
)  # fmt: skip
