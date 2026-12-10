"""Draw Mancia, an original island, as a tile mask (``data/mancia.txt``).

Usage: uv run python -m scripts.make_mancia
The island is long from north to south: a narrow cape in the north, a broad hilly middle, a
deep bay on the east coast closed by a hooked headland, and a tail that curls east in the
south. One large island and a few islets lie off the east coast, one more off the north-west.
A straight strip runs down the north-east (the Farm's fields lie along it). The coast is the
union of rounded shapes along a spine, roughened by value noise. The output is the same on
every run. Characters: ``~`` sea, ``#`` land, ``w`` lake, ``.`` road.
"""

from __future__ import annotations

import math
from pathlib import Path

__all__ = ["OUT", "draw", "main"]

OUT = Path(__file__).resolve().parent.parent / "app/world/map_service/data/mancia.txt"
W, H = 120, 150

# The spine of the main island: (x, y, radius), north to south.
SPINE = [(64, 7, 4), (63, 16, 11), (59, 30, 21), (55, 48, 26), (52, 66, 25), (49, 84, 22),
         (45, 100, 17), (40, 114, 13), (36, 126, 9), (41, 136, 6), (50, 140, 4)]  # fmt: skip
# The hooked headland south of the bay, and the islands: (x0, y0, x1, y1, radius).
HOOK = [(66, 88, 80, 86, 5), (80, 86, 87, 79, 4), (87, 79, 88, 73, 3)]
ISLANDS = [(96, 96, 106, 100, 7), (94, 104, 99, 112, 4), (95, 62, 95, 62, 3),
           (103, 54, 104, 55, 2), (91, 118, 91, 118, 2), (12, 10, 20, 8, 4)]  # fmt: skip
BAY = (80, 72, 15, 9)  # centre x, centre y, half width, half height
LAKE = (40, 60, 4, 3)
ROADS = [
    [(64, 9), (62, 20), (58, 34), (57, 44), (57, 64), (52, 76), (48, 92), (43, 106), (38, 120),
     (39, 132)],
    [(57, 44), (74, 44), (74, 17)],  # the long straight strip in the north-east
    [(57, 49), (44, 49), (32, 52)],  # west to the Graveyard and the Black Market
    [(52, 76), (62, 86), (78, 85)],  # out along the headland
]  # fmt: skip


def _hash(x: int, y: int) -> float:
    h = (x * 374761393 + y * 668265263 + 1442695041) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return (h ^ (h >> 16)) / 0xFFFFFFFF


def _noise(x: float, y: float) -> float:
    """Smooth value noise in -1..1."""
    x0, y0 = math.floor(x), math.floor(y)
    fx, fy = x - x0, y - y0
    sx, sy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    top = _hash(x0, y0) + (_hash(x0 + 1, y0) - _hash(x0, y0)) * sx
    low = _hash(x0, y0 + 1) + (_hash(x0 + 1, y0 + 1) - _hash(x0, y0 + 1)) * sx
    return 2 * (top + (low - top) * sy) - 1


def _segment(px: float, py: float, seg: tuple) -> float:
    """How far inside a rounded segment the point is: 1 on its line, 0 at its edge."""
    x0, y0, x1, y1, r0, r1 = seg
    dx, dy = x1 - x0, y1 - y0
    t = 0.0 if dx == dy == 0 else max(0.0, min(1.0, ((px - x0) * dx + (py - y0) * dy)
                                         / (dx * dx + dy * dy)))  # fmt: skip
    r = r0 + (r1 - r0) * t
    return 1 - math.hypot(px - (x0 + dx * t), py - (y0 + dy * t)) / r


def _shapes() -> list[tuple]:
    spine = [(a[0], a[1], b[0], b[1], a[2], b[2]) for a, b in zip(SPINE, SPINE[1:], strict=False)]
    other = [(x0, y0, x1, y1, r, r) for x0, y0, x1, y1, r in HOOK + ISLANDS]
    return spine + other


def _inside(x: float, y: float, oval: tuple) -> float:
    cx, cy, rx, ry = oval
    return ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2


def _land(x: int, y: int, shapes: list[tuple]) -> bool:
    px, py = x + 0.5, y + 0.5
    rough = 0.28 * _noise(px / 7, py / 7) + 0.13 * _noise(px / 2.5, py / 2.5)
    score = max(_segment(px, py, s) for s in shapes) + rough
    if _inside(px, py, BAY) + 0.3 * _noise(px / 4, py / 4) < 1:
        return False
    return score > 0.05


def _line(cells: list[list[str]], a: tuple[int, int], b: tuple[int, int]) -> None:
    steps = max(abs(b[0] - a[0]), abs(b[1] - a[1]), 1)
    for i in range(steps + 1):
        x = round(a[0] + (b[0] - a[0]) * i / steps)
        y = round(a[1] + (b[1] - a[1]) * i / steps)
        if cells[y][x] == "#":
            cells[y][x] = "."


def draw() -> list[str]:
    shapes = _shapes()
    cells = [["#" if _land(x, y, shapes) else "~" for x in range(W)] for y in range(H)]
    for y in range(H):
        for x in range(W):
            if cells[y][x] == "#" and _inside(x + 0.5, y + 0.5, LAKE) < 1:
                cells[y][x] = "w"
    for road in ROADS:
        for a, b in zip(road, road[1:], strict=False):
            _line(cells, a, b)
    return ["".join(row) for row in cells]


def main() -> None:
    OUT.write_text("\n".join(draw()) + "\n", encoding="utf-8")
    print(f"wrote {OUT} ({W} x {H})")


if __name__ == "__main__":
    main()
