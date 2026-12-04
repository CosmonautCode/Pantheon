"""The tile grid the Viewer draws and the paths are found on. Built once from the places.

Tiles: ``"`` grass, ``.`` path, ``#`` building, ``D`` door, ``~`` water, ``T`` tree,
``P`` plaza, ``,`` lawn, ``F`` field, ``G`` the gate.
"""

from __future__ import annotations

from functools import lru_cache

from app.world.map_service.functions.places import HEIGHT, PLACES, WIDTH

__all__ = ["WALKABLE", "grid", "walkable"]

WALKABLE = frozenset('".,DPFG')
_ROADS_Y = (9, 23)
_ROADS_X = (14, 27, 38)
_TREES = ((0, 0), (12, 9), (22, 7), (30, 8), (46, 20), (47, 30), (20, 23), (36, 28), (44, 9))
_OPEN_FILL = {"square": "P", "park": ",", "farm": "F", "market": "P", "pond": "~"}


def _line(cells: list[list[str]], start: tuple[int, int], end: tuple[int, int]) -> None:
    """An L-shaped path from a door to a road: down or up first, then across."""
    (x0, y0), (x1, y1) = start, end
    step = 1 if y1 >= y0 else -1
    for y in range(y0, y1 + step, step):
        if cells[y][x0] == '"':
            cells[y][x0] = "."
    step = 1 if x1 >= x0 else -1
    for x in range(x0, x1 + step, step):
        if cells[y1][x] == '"':
            cells[y1][x] = "."


@lru_cache
def grid() -> tuple[str, ...]:
    cells = [['"'] * WIDTH for _ in range(HEIGHT)]
    for y in _ROADS_Y:
        for x in range(WIDTH):
            cells[y][x] = "."
    for x in _ROADS_X:
        for y in range(HEIGHT):
            cells[y][x] = "."
    for place in PLACES.values():
        fill = _OPEN_FILL.get(place.key, "#") if not place.indoor else "#"
        for y in range(place.y, place.y + place.h):
            for x in range(place.x, place.x + place.w):
                cells[y][x] = fill
    for place in PLACES.values():
        dx, dy = place.door
        if place.indoor:
            cells[dy - 1][dx] = "D"
        cells[dy][dx] = "."
        road = min(_ROADS_Y, key=lambda ry: abs(ry - dy))
        _line(cells, (dx, dy), (dx, road))
    for x, y in _TREES:
        if cells[y][x] == '"':
            cells[y][x] = "T"
    cells[0][WIDTH - 1] = "G"
    return tuple("".join(row) for row in cells)


def walkable(x: int, y: int) -> bool:
    if not (0 <= x < WIDTH and 0 <= y < HEIGHT):
        return False
    return grid()[y][x] in WALKABLE
