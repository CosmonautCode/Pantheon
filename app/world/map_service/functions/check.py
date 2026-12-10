"""Can a map be played? (plan 18) The map editor's checks, made with the game's own tile code:
every place on dry land, none overlapping, every door walkable from the Square, and the
Harbour's pier out over open water. A draft lists the places it still lacks. The open world's
map is put back afterwards.
"""

from __future__ import annotations

from collections import deque

from app.world.map_service.functions import custom, places, tiles
from app.world.map_service.functions.map_common import describe
from app.world.map_service.models.mapdata import MapData

__all__ = ["problems"]

_PROBE = "__check__"  # the key a map is drawn under while it is checked


def _rects(data: MapData) -> list[tuple[str, int, int, int, int]]:
    found = [(k, *v) for k, v in data.places.items()]
    return found + [(f"home_{n}", x, y, 3, 2) for n, (x, y) in enumerate(data.homes, start=1)]


def _dry(data: MapData, problems: list[dict], rects: list) -> None:
    taken: dict[tuple[int, int], str] = {}
    for key, x, y, w, h in rects:
        cells = [(cx, cy) for cx in range(x, x + w) for cy in range(y, y + h)]
        if any(data.rows[cy][cx] in "~w" for cx, cy in cells):
            problems.append({"place": key, "text": "stands partly in water"})
        clash = {taken[c] for c in cells if c in taken}
        if clash:
            problems.append({"place": key, "text": f"overlaps {', '.join(sorted(clash))}"})
        taken.update((c, key) for c in cells)
        door_x, door_y = x + w // 2, y + h
        if data.rows[door_y][door_x] in "~w":
            problems.append({"place": key, "text": "its door opens onto water"})


def _reach(grid: tuple[str, ...], start: tuple[int, int]) -> set[tuple[int, int]]:
    seen, todo = {start}, deque([start])
    while todo:
        x, y = todo.popleft()
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if (nx, ny) not in seen and tiles.walkable(nx, ny):
                seen.add((nx, ny))
                todo.append((nx, ny))
    return seen


def problems(data: MapData) -> list[dict]:
    """Every reason the map cannot be played, each naming a place where it can (or None)."""
    found: list[dict] = []
    rects = _rects(data)
    _dry(data, found, rects)
    lacking = custom.missing(data)
    found += [{"place": None, "need": k, "text": f"{describe(k)['name']} is not placed yet"}
              for k in lacking]  # fmt: skip
    if not data.homes:
        found.append({"place": None, "need": "home", "text": "no houses yet"})
    if lacking or not data.homes:
        return found  # the walking checks need every place
    try:
        spec = custom.spec_of(data.model_copy(update={"key": _PROBE}))
    except ValueError as err:
        return found + [{"place": None, "text": str(err)}]
    before = places.current().key
    places.MAPS[_PROBE] = spec
    try:
        places.select(_PROBE)
        grid = tiles.grid()
        seen = _reach(grid, places.PLACES["square"].door)
        for key, *_ in rects:
            if places.PLACES[key].door not in seen:
                found.append({"place": key, "text": "cannot be walked to from the Square"})
        near = ((1, 0), (-1, 0), (0, 1), (0, -1))
        docks = any(
            grid[y][x] == "W" and any(grid[y + dy][x + dx] == "~" for dx, dy in near)
            for y in range(1, data.height - 1) for x in range(1, data.width - 1)
        )  # fmt: skip
        if not docks:
            found.append({"place": "port", "text": "the pier does not reach open water"})
    finally:
        places.MAPS.pop(_PROBE, None)
        places.select(before)
        tiles.clear()  # drop the probe's grid
    return found
