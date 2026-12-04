"""The tile grid of Halden island: what the Viewer draws and the paths are found on.

Built once from the places. Tiles: ``~`` sea, ``s`` sand, ``"`` grass, ``.`` path,
``P`` cobbles, ``,`` lawn, ``F`` field, ``w`` fresh water, ``W`` planks (quay and pier),
``#`` building, ``D`` door, ``T`` tree.
"""

from __future__ import annotations

from functools import lru_cache

from app.world.map_service.functions import places
from app.world.map_service.functions.map_common import hash01
from app.world.map_service.functions.places import PLACES

__all__ = ["WALKABLE", "grid", "is_land", "walkable"]

WALKABLE = frozenset('s".P,FWD')
_OPEN_FILL = {"square": "P", "park": ",", "farm": "F", "market": "P", "port": "W"}


def is_land(x: int, y: int) -> bool:
    return places.current().is_land(x, y)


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
    for y in range(places.height()):
        for x in range(places.width()):
            if cells[y][x] != '"':
                continue
            near = [(x + a, y + b) for a in (-1, 0, 1) for b in (-1, 0, 1)]
            if any(
                not (0 <= nx < places.width() and 0 <= ny < places.height()) or cells[ny][nx] == "~"
                for nx, ny in near
            ):
                cells[y][x] = "s"


def _pier(cells: list[list[str]]) -> None:
    dx, dy = PLACES["port"].door
    for y in range(dy, min(places.height(), dy + places.current().pier_length + 3)):
        for x in (dx, dx + 1):
            cells[y][x] = "W"


def _trees(cells: list[list[str]]) -> None:
    for y in range(1, places.height() - 1):
        for x in range(1, places.width() - 1):
            near = {cells[y + b][x + a] for a in (-1, 0, 1) for b in (-1, 0, 1)}
            if cells[y][x] == '"' and near <= {'"', "T", "s"} and hash01(x, y) < 0.16:
                cells[y][x] = "T"


def grid() -> tuple[str, ...]:
    return _grid(places.current().key)


@lru_cache(maxsize=4)
def _grid(map_key: str) -> tuple[str, ...]:
    cells = [
        ['"' if is_land(x, y) else "~" for x in range(places.width())]
        for y in range(places.height())
    ]
    _coast(cells)
    for y in places.current().roads_y:
        for x in range(places.width()):
            if cells[y][x] == '"':
                cells[y][x] = "."
    for x in places.current().roads_x:
        for y in range(places.height()):
            if cells[y][x] == '"':
                cells[y][x] = "."
    lake = places.current().is_lake
    if lake:
        for y in range(places.height()):
            for x in range(places.width()):
                if cells[y][x] == '"' and lake(x, y):
                    cells[y][x] = "w"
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
        road = min(places.current().roads_y, key=lambda ry: abs(ry - dy))
        _line(cells, (dx, dy), (dx, road))
    _trees(cells)
    return tuple("".join(row) for row in cells)


def walkable(x: int, y: int) -> bool:
    if not (0 <= x < places.width() and 0 <= y < places.height()):
        return False
    return grid()[y][x] in WALKABLE
