"""Halden: the first island, a squared-off oval (48 x 32)."""

from __future__ import annotations

from app.world.map_service.functions.map_common import build, wobble
from app.world.map_service.models.mapspec import MapSpec

__all__ = ["HALDEN"]


def _land(x: int, y: int) -> bool:
    dx, dy = abs(x + 0.5 - 23.5) / 23.0, abs(y + 0.5 - 15.5) / 15.0
    return dx**4 + dy**4 + wobble(x, y) <= 1.0


HALDEN = MapSpec(
    key="halden", label="Halden (small oval island)", width=48, height=32,
    places=build(
        [(6 + c * 4, 4 + r * 4) for r in range(2) for c in range(5)]
        + [(40, 22), (38, 25), (3, 19), (3, 22), (22, 27), (9, 27), (40, 4), (32, 7), (19, 23)],
        {"library": (27, 4, 6, 3), "press": (34, 4, 5, 3), "terminal": (40, 8, 4, 3),
         "cafe": (5, 13, 7, 3), "square": (16, 12, 10, 5), "town_hall": (29, 12, 7, 4),
         "watch_house": (38, 13, 6, 4), "market": (12, 20, 9, 3), "clinic": (33, 19, 6, 3),
         "workshop": (24, 19, 7, 3), "park": (14, 25, 8, 3), "farm": (4, 24, 9, 3),
         "port": (25, 25, 8, 2), "tavern": (7, 2, 4, 2), "bank": (15, 2, 4, 2),
         "graveyard": (29, 2, 4, 2), "black_market": (3, 6, 3, 2)},
    ),
    is_land=_land, roads_y=(10, 18), roads_x=(13, 27, 37),
)  # fmt: skip
