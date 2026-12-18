"""Where a new place can stand (doc 35 section 2). Villagers cannot pick map coordinates well, so
the server finds up to three free sites and names each in plain words ("east of the Market").

A site is a rectangle of open land (grass or trees, which are cleared), one tile clear of every
place and of water, with a walkable tile below the middle of its bottom edge for the door.
Sites close to a road and to the Square come first."""

from __future__ import annotations

from app.world.map_service import get_map_manager

__all__ = ["at", "find", "free", "name_of", "overlaps"]

_OPEN = frozenset('"T')  # grass and trees can be built on
_ROADS = frozenset(".P")


def _taken(ignore: str | None = None) -> set[tuple[int, int]]:
    cells = set()
    for p in get_map_manager().places():
        if p.key == ignore:
            continue
        for y in range(p.y - 1, p.y + p.h + 2):  # a tile of margin, and the door row
            for x in range(p.x - 1, p.x + p.w + 1):
                cells.add((x, y))
    return cells


def _fits(grid: tuple[str, ...], taken: set, x: int, y: int, w: int, h: int) -> bool:
    if y + h >= len(grid) or x + w >= len(grid[0]) or x < 1 or y < 1:
        return False
    for cy in range(y, y + h):
        for cx in range(x, x + w):
            if (cx, cy) in taken or grid[cy][cx] not in _OPEN:
                return False
    door = grid[y + h][x + w // 2]
    return door in _OPEN or door in _ROADS


def free(site: dict, ignore: str | None = None) -> bool:
    """Can ``site`` still be built on? Another building site may have taken it since it was
    offered. ``ignore``: a place that does not count (the site's own)."""
    grid = get_map_manager().grid()
    return _fits(grid, _taken(ignore), site["x"], site["y"], site["w"], site["h"])


def overlaps(site: dict, ignore: frozenset[str] = frozenset()) -> bool:
    """Does ``site`` share ground with another place (``ignore``: keys that do not count, its
    own among them)? Only the rectangles count: once a site stands, its own tiles are built on,
    so ``free`` would always say no."""
    x, y, w, h = site["x"], site["y"], site["w"], site["h"]
    return any(p.key not in ignore and x < p.x + p.w and p.x < x + w
               and y < p.y + p.h and p.y < y + h for p in get_map_manager().places())  # fmt: skip


def name_of(x: int, y: int, w: int, h: int) -> str:
    """ "east of the Market": the nearest place and the direction from it."""
    maps = get_map_manager()
    cx, cy = x + w / 2, y + h / 2
    best = min((p for p in maps.places() if p.kind != "home"),
               key=lambda p: (p.x + p.w / 2 - cx) ** 2 + (p.y + p.h / 2 - cy) ** 2)  # fmt: skip
    dx, dy = cx - (best.x + best.w / 2), cy - (best.y + best.h / 2)
    way = ("east" if dx > 0 else "west") if abs(dx) >= abs(dy) else ("south" if dy > 0 else "north")
    return f"{way} of {best.name}"


def find(w: int, h: int, limit: int = 3) -> list[dict]:
    """Up to ``limit`` free sites for a ``w`` by ``h`` place, best first, not overlapping."""
    maps = get_map_manager()
    grid, taken = maps.grid(), _taken()
    roads = [(x, y) for y, row in enumerate(grid) for x, ch in enumerate(row) if ch in _ROADS]
    square = maps.place("square")
    sx, sy = (square.x, square.y) if square else (len(grid[0]) // 2, len(grid) // 2)
    scored = []
    for y in range(1, len(grid) - h - 1):
        for x in range(1, len(grid[0]) - w - 1):
            if not _fits(grid, taken, x, y, w, h):
                continue
            door = (x + w // 2, y + h)
            road = min((abs(door[0] - rx) + abs(door[1] - ry) for rx, ry in roads), default=50)
            scored.append((road * 3 + (abs(x - sx) + abs(y - sy)) / 10, x, y))
    found: list[dict] = []
    for _, x, y in sorted(scored):
        if any(not (x + w + 1 <= s["x"] or s["x"] + s["w"] + 1 <= x or y + h + 2 <= s["y"]
                    or s["y"] + s["h"] + 2 <= y) for s in found):  # fmt: skip
            continue
        found.append({"x": x, "y": y, "w": w, "h": h, "name": name_of(x, y, w, h)})
        if len(found) == limit:
            break
    return found


def at(x: int, y: int, w: int, h: int) -> dict:
    """The Overseer's own spot (doc 35): the site with ``(x, y)`` as its top-left tile.
    Raises ``ValueError`` with the reason when a ``w`` by ``h`` place cannot stand there."""
    maps = get_map_manager()
    grid = maps.grid()
    if not _fits(grid, _taken(), x, y, w, h):
        raise ValueError("It cannot stand there: it needs open land (grass or trees), a "
                         "tile clear of every place and water, and room for its door.")  # fmt: skip
    return {"x": x, "y": y, "w": w, "h": h, "name": name_of(x, y, w, h)}
