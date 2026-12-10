"""Lemnos, traced from an OpenStreetMap drawing of the island (``data/lemnos.txt``, made by
``scripts/trace_svg.py``): its real coast, lakes and roads on a 150 x 124 grid.

The main town is Myrina, on the west coast, with its harbour, Library, Anchor, Workshop and
Bank; the houses stand just north-east of town on the road to the Farm, and the Statue of Themis is
on Cape Plaka in the far north-east.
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
    key="lemnos", label="Lemnos (traced from OpenStreetMap)", width=_W, height=_H,
    places=build(
        # Houses: three rows just north-east of town, on the road to the Farm.
        [(30 + 4 * c, 49) for c in range(5)] + [(30 + 4 * c, 53) for c in range(5)]
        + [(30 + 4 * c, 57) for c in range(4)] + [(50, 57), (54, 57)]
        + [(30, 45), (34, 45), (38, 45)],
        {"cafe": (20, 73, 6, 3), "square": (27, 73, 10, 5), "market": (38, 74, 9, 3),
         "town_hall": (24, 80, 7, 3), "press": (32, 81, 5, 3), "watch_house": (38, 80, 5, 3),
         "clinic": (48, 68, 6, 3), "port": (14, 77, 5, 2), "library": (22, 63, 6, 3),
         "park": (18, 86, 7, 2), "farm": (48, 42, 10, 4), "workshop": (38, 63, 7, 3),
         "terminal": (138, 9, 3, 2), "bank": (24, 68, 5, 3), "tavern": (30, 63, 6, 3),
         "black_market": (77, 55, 3, 2), "graveyard": (60, 56, 6, 3)},
    ),
    is_land=_land, roads_y=(), roads_x=(), pier_length=6, tiles_per_minute=4,
    is_lake=is_lake, mask=MASK, pier_dir="left",
)  # fmt: skip
