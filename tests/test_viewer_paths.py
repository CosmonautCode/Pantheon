"""Doc 34 section 7: walkers follow the paths. The viewer's route goes round buildings, and on
the real map it keeps to the roads more than the shortest way does, and is not much longer."""

from __future__ import annotations

import json
import shutil
import subprocess
from collections import deque
from pathlib import Path

import pytest

from app.world.map_service import get_map_manager
from app.world.map_service.functions import tiles
from app.world.village_service import get_village_manager

ROOT = Path(__file__).resolve().parent.parent
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")


def _route(tmp_path, grid: list[str], start: list[float], end: list[float]) -> dict:
    case = tmp_path / "case.json"
    case.write_text(json.dumps({"grid": grid, "walkable": "".join(sorted(tiles.WALKABLE)),
                                "from": start, "to": end}), encoding="utf-8")  # fmt: skip
    out = subprocess.run(["node", str(ROOT / "tests" / "js" / "paths.mjs"), str(case),
                          str(ROOT / "app" / "web")], capture_output=True, text=True,
                         timeout=60, check=False)  # fmt: skip
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout.strip().splitlines()[-1])


ROADS = set(".PWD")


def _shortest(grid: list[str], a: tuple[int, int], b: tuple[int, int]) -> list[tuple[int, int]]:
    """The shortest way over walkable tiles (breadth-first, as the server counts walks)."""
    seen, queue = {a: None}, deque([a])
    while queue:
        x, y = queue.popleft()
        if (x, y) == b:
            found, at = [], b
            while at is not None:
                found.append(at)
                at = seen[at]
            return found[::-1]
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            inside = 0 <= ny < len(grid) and 0 <= nx < len(grid[ny])
            if inside and grid[ny][nx] in tiles.WALKABLE and (nx, ny) not in seen:
                seen[(nx, ny)] = (x, y)
                queue.append((nx, ny))
    raise AssertionError("no path")


def test_a_walk_goes_round_a_building(tmp_path):
    grid = ["......", ".####.", ".####.", "......"]
    found = _route(tmp_path, grid, [0.5, 1.5], [5.5, 1.5])
    assert all(grid[int(y)][int(x)] != "#" for x, y in found["route"])
    assert found["length"] > 5  # not the straight line through the wall


@pytest.mark.parametrize(("start", "end"), [("square", "farm"), ("cafe", "port"),
                                            ("graveyard", "market")])  # fmt: skip
def test_walks_keep_to_the_roads_on_the_real_map(tmp_path, world, start, end):
    maps = get_map_manager()
    grid = list(maps.grid())
    a, b = maps.place(start).door, maps.place(end).door
    found = _route(tmp_path, grid, [a[0] + 0.5, a[1] + 0.5], [b[0] + 0.5, b[1] + 0.5])
    short = _shortest(grid, tuple(a), tuple(b))

    def on_road(path) -> float:
        return sum(grid[y][x] in ROADS for x, y in path) / len(path)

    assert on_road([tuple(t) for t in found["tiles"]]) >= on_road(short)
    assert len(found["tiles"]) <= 2 * len(short) + 2


def test_the_snapshot_sends_the_walkable_tiles(world):
    walkable = get_village_manager().snapshot(include_map=True)["map"]["walkable"]
    assert set(walkable) == set(tiles.WALKABLE)
