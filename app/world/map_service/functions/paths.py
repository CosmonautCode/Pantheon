"""Walking distances between places, found on the tile grid (breadth-first search)."""

from __future__ import annotations

from collections import deque
from functools import lru_cache

from app.world.map_service.functions import places, tiles

__all__ = ["clear", "distance", "walk_energy", "walk_minutes"]


@lru_cache(maxsize=128)
def _from(start: tuple[int, int], map_key: str = "") -> dict[tuple[int, int], int]:
    seen = {start: 0}
    queue = deque([start])
    while queue:
        x, y = queue.popleft()
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if (nx, ny) not in seen and tiles.walkable(nx, ny):
                seen[(nx, ny)] = seen[(x, y)] + 1
                queue.append((nx, ny))
    return seen


def clear() -> None:
    """Forget the walked distances (after a map is saved again under the same key)."""
    _from.cache_clear()


def distance(a: str, b: str) -> int:
    """Tiles walked from ``a``'s door to ``b``'s door. Raises ``KeyError`` for unknown places."""
    if a == b:
        return 0
    start, goal = places.PLACES[a].door, places.PLACES[b].door
    found = _from(start, places.current().key).get(goal)
    if found is None:
        raise KeyError(f"no path from {a} to {b}")
    return found


def walk_minutes(a: str, b: str, *, storm: bool = False) -> int:
    """Village minutes to walk: 5 to step out, then one minute per few tiles. A storm doubles."""
    if a == b:
        return 0
    minutes = 5 + distance(a, b) // places.current().tiles_per_minute
    return minutes * 2 if storm else minutes


def walk_energy(a: str, b: str) -> int:
    """Energy a walk costs: 1 for most walks, 2 across the village."""
    return 0 if a == b else 1 + min(1, distance(a, b) // 50)
