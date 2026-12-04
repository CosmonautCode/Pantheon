"""Turn an OpenStreetMap-style SVG of an island into a tile mask for a map.

Usage: uv run python -m scripts.trace_svg <map.svg> <width> <out.txt>
The grid covers the land with a small sea margin; the height follows the island's shape.
Characters: ``~`` sea, ``#`` land, ``w`` lake, ``.`` road. Land shapes are the paths filled
rgb(242, 239, 233); lakes are filled rgb(181, 208, 208); roads are strokes in the primary,
secondary and minor road colours.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

LAND, WATER = "rgb(242, 239, 233)", "rgb(181, 208, 208)"
ROADS = ("rgb(236, 152, 154)", "rgb(254, 204, 139)", "rgb(255, 255, 255)")
_NUM = re.compile(r"[-+]?(?:\d*\.\d+|\d+)(?:[eE][-+]?\d+)?")


def subpaths(d: str) -> list[list[tuple[float, float]]]:
    """Absolute M/L/C/Z paths (as Cairo writes them) as lists of points; curves sampled."""
    found, current, pos = [], [], (0.0, 0.0)
    for cmd, args in re.findall(r"([MLCZ])([^MLCZ]*)", d):
        nums = [float(n) for n in _NUM.findall(args)]
        if cmd == "M":
            if current:
                found.append(current)
            pos = (nums[0], nums[1])
            current = [pos]
            for i in range(2, len(nums), 2):
                pos = (nums[i], nums[i + 1])
                current.append(pos)
        elif cmd == "L":
            for i in range(0, len(nums), 2):
                pos = (nums[i], nums[i + 1])
                current.append(pos)
        elif cmd == "C":
            for i in range(0, len(nums), 6):
                (x1, y1, x2, y2, x3, y3) = nums[i : i + 6]
                x0, y0 = pos
                for k in range(1, 9):
                    t = k / 8
                    a, b, c, e = (1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t**2, t**3
                    current.append((a * x0 + b * x1 + c * x2 + e * x3,
                                    a * y0 + b * y1 + c * y2 + e * y3))  # fmt: skip
                pos = (x3, y3)
        elif cmd == "Z" and current:
            found.append(current)
            current = []
    if current:
        found.append(current)
    return found


def inside(px: float, py: float, rings: list[list[tuple[float, float]]]) -> bool:
    hit = False
    for ring in rings:
        n = len(ring)
        for i in range(n):
            (x1, y1), (x2, y2) = ring[i], ring[(i + 1) % n]
            if (y1 > py) != (y2 > py) and px < (x2 - x1) * (py - y1) / (y2 - y1) + x1:
                hit = not hit
    return hit


def _extent(vb: list[float], lands: list) -> tuple[float, float, float, float]:
    """The land's bounding box inside the drawing, from a coarse raster (shapes may reach
    far outside the visible map)."""
    step = vb[2] / 120
    hits = [
        (vb[0] + (i + 0.5) * step, vb[1] + (j + 0.5) * step)
        for j in range(int(vb[3] / step))
        for i in range(120)
        if any(inside(vb[0] + (i + 0.5) * step, vb[1] + (j + 0.5) * step, r) for r in lands)
    ]
    xs, ys = [h[0] for h in hits], [h[1] for h in hits]
    return min(xs) - step, min(ys) - step, max(xs) + step, max(ys) + step


def main() -> int:
    svg, width, out = sys.argv[1], int(sys.argv[2]), Path(sys.argv[3])
    text = Path(svg).read_text(encoding="utf-8")
    vb = [float(v) for v in re.search(r'viewBox="([^"]+)"', text).group(1).split()]
    body = text[text.index("</defs>"):]
    lands, lakes, roads = [], [], []
    for attrs in re.findall(r"<path\b([^>]*)>", body):
        style = re.search(r'style="([^"]*)"', attrs).group(1)
        d = re.search(r'\bd="([^"]*)"', attrs).group(1)
        if f"fill: {LAND}" in style:
            lands.append(subpaths(d))
        elif f"fill: {WATER}" in style:
            lakes.append(subpaths(d))
        elif any(f"stroke: {c}" in style for c in ROADS):
            roads.extend(subpaths(d))
    x0, y0, x1, y1 = _extent(vb, lands)
    margin = (x1 - x0) * 0.04
    vb = [x0 - margin, y0 - margin, x1 - x0 + 2 * margin, y1 - y0 + 2 * margin]
    sx = sy = vb[2] / width
    height = int(vb[3] / sy) + 1
    grid = [["~"] * width for _ in range(height)]
    for y in range(height):
        for x in range(width):
            px, py = vb[0] + (x + 0.5) * sx, vb[1] + (y + 0.5) * sy
            if any(inside(px, py, rings) for rings in lands):
                grid[y][x] = "w" if any(inside(px, py, r) for r in lakes) else "#"
    for line in roads:
        for (x1, y1), (x2, y2) in zip(line, line[1:], strict=False):
            steps = max(1, int(max(abs(x2 - x1), abs(y2 - y1)) / (min(sx, sy) / 2)))
            for k in range(steps + 1):
                gx = int((x1 + (x2 - x1) * k / steps - vb[0]) / sx)
                gy = int((y1 + (y2 - y1) * k / steps - vb[1]) / sy)
                if 0 <= gx < width and 0 <= gy < height and grid[gy][gx] == "#":
                    grid[gy][gx] = "."
    out.write_text("\n".join("".join(r) for r in grid) + "\n", encoding="utf-8")
    print(f"wrote {out}: {width} x {height}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
