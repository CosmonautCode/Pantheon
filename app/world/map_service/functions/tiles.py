"""The tile grid of Halden island: what the Viewer draws and the paths are found on.

Built once from the places. Tiles: ``~`` sea, ``s`` sand, ``"`` grass, ``.`` path,
``P`` cobbles, ``,`` lawn, ``F`` field, ``w`` fresh water, ``W`` planks (quay and pier),
``#`` building, ``D`` door, ``T`` tree.
"""

from __future__ import annotations

import math
from functools import lru_cache

from app.world.map_service.functions.places import HEIGHT, PLACES, WIDTH

__all__ = ["WALKABLE", "grid", "is_land", "walkable"]

WALKABLE = frozenset('s".P,FWD')
_ROADS_Y = (10, 18)
_ROADS_X = (13, 27, 37)
_OPEN_FILL = {"square": "P", "park": ",", "farm": "F", "market": "P", "pond": "w", "port": "W"}
_CX, _CY, _RX, _RY = 23.5, 15.5, 23.0, 15.0


def _hash(x: int, y: int) -> float:
    h = (x * 374761393 + y * 668265263) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return (h ^ (h >> 16)) / 0xFFFFFFFF


def is_land(x: int, y: int) -> bool:
    """A squared-off oval with a wobbly coast."""
    dx, dy = abs(x + 0.5 - _CX) / _RX, abs(y + 0.5 - _CY) / _RY
    wobble = 0.09 * math.sin(x * 0.7) + 0.07 * math.cos(y * 0.9 + x * 0.3)
    return dx**4 + dy**4 + wobble <= 1.0


def _line(cells: list[list[str]], start: tuple[int, int], end: tuple[int, int]) -> None:
    """An L-shaped path from a door to a road: up or down first, then across."""
    (x0, y0), (x1, y1) = start, end
    step = 1 if y1 >= y0 else -1
    for y in range(y0, y1 + step, step):
        if cells[y][x0] in '"s':
            cells[y][x0] = "."
    step = 1 if x1 >= x0 else -1
    for x in range(x0, x1 + step, step):
        if cells[y1][x] in '"s':
            cells[y1][x] = "."


def _coast(cells: list[list[str]]) -> None:
    for y in range(HEIGHT):
        for x in range(WIDTH):
            if cells[y][x] != '"':
                continue
            near = [(x + a, y + b) for a in (-1, 0, 1) for b in (-1, 0, 1)]
            if any(not (0 <= nx < WIDTH and 0 <= ny < HEIGHT) or cells[ny][nx] == "~"
                   for nx, ny in near):  # fmt: skip
                cells[y][x] = "s"


def _pier(cells: list[list[str]]) -> None:
    dx, dy = PLACES["port"].door
    for y in range(dy, HEIGHT):
        for x in (dx, dx + 1):
            cells[y][x] = "W"


def _trees(cells: list[list[str]]) -> None:
    for y in range(1, HEIGHT - 1):
        for x in range(1, WIDTH - 1):
            near = {cells[y + b][x + a] for a in (-1, 0, 1) for b in (-1, 0, 1)}
            if cells[y][x] == '"' and near <= {'"', "T", "s"} and _hash(x, y) < 0.16:
                cells[y][x] = "T"


@lru_cache
def grid() -> tuple[str, ...]:
    cells = [['"' if is_land(x, y) else "~" for x in range(WIDTH)] for y in range(HEIGHT)]
    _coast(cells)
    for y in _ROADS_Y:
        for x in range(WIDTH):
            if cells[y][x] == '"':
                cells[y][x] = "."
    for x in _ROADS_X:
        for y in range(HEIGHT):
            if cells[y][x] == '"':
                cells[y][x] = "."
    for place in PLACES.values():
        fill = "#" if place.indoor else _OPEN_FILL.get(place.key, "P")
        for y in range(place.y, place.y + place.h):
            for x in range(place.x, place.x + place.w):
                cells[y][x] = fill
    _pier(cells)
    for place in PLACES.values():
        dx, dy = place.door
        if place.indoor:
            cells[dy - 1][dx] = "D"
        if cells[dy][dx] not in "W":
            cells[dy][dx] = "."
        road = min(_ROADS_Y, key=lambda ry: abs(ry - dy))
        _line(cells, (dx, dy), (dx, road))
    _trees(cells)
    return tuple("".join(row) for row in cells)


def walkable(x: int, y: int) -> bool:
    if not (0 <= x < WIDTH and 0 <= y < HEIGHT):
        return False
    return grid()[y][x] in WALKABLE
