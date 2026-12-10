"""Plan 18: the map editor's working parts, run in Node on a real map: painting with a brush,
undo and redo, keeping a building inside the map, adding and removing houses, resizing, and
the placing rules (dry land, no overlap, the Harbour on the coast)."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from app.world.map_service import get_map_manager
from app.world.map_service.functions import places, tiles

ROOT = Path(__file__).resolve().parent.parent
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")


def _drive(tmp_path, key: str) -> list[dict]:
    path = tmp_path / f"{key}.json"
    path.write_text(get_map_manager().map_data(key).model_dump_json(), encoding="utf-8")
    driver = ROOT / "tests" / "js" / "mapedit_tools.mjs"
    out = subprocess.run(
        ["node", str(driver), str(path), str(ROOT / "app" / "web")],
        capture_output=True, text=True, timeout=60, check=False,
    )  # fmt: skip
    assert out.returncode == 0, out.stderr
    return [json.loads(line) for line in out.stdout.strip().splitlines()]


def test_the_map_editor_paints_moves_and_undoes_on_a_real_map(tmp_path):
    found = _drive(tmp_path, "lemnos")[-1]
    assert found == {key: True for key in found} and len(found) == 15, found


@pytest.mark.parametrize("key", ["lemnos", "mancia"])  # a pier to the left, and one down
def test_the_dotted_pier_in_the_editor_is_where_the_game_lays_the_pier(tmp_path, key):
    shown = {tuple(t) for t in _drive(tmp_path, key)[0]["pier"]}
    before = places.current().key
    places.select(key)
    try:
        x, y, w, h = get_map_manager().map_data(key).places["port"]
        planks = {
            (tx, ty)
            for ty, row in enumerate(tiles.grid())
            for tx, ch in enumerate(row)
            if ch == "W" and not (x <= tx < x + w and y <= ty < y + h)  # the quay is the place
        }
    finally:
        places.select(before)
    assert shown and shown == planks
