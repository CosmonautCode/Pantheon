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

ROOT = Path(__file__).resolve().parent.parent
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")


def test_the_map_editor_paints_moves_and_undoes_on_a_real_map(tmp_path):
    path = tmp_path / "lemnos.json"
    path.write_text(get_map_manager().map_data("lemnos").model_dump_json(), encoding="utf-8")
    driver = ROOT / "tests" / "js" / "mapedit_tools.mjs"
    out = subprocess.run(
        ["node", str(driver), str(path), str(ROOT / "app" / "web")],
        capture_output=True, text=True, timeout=60, check=False,
    )  # fmt: skip
    assert out.returncode == 0, out.stderr
    found = json.loads(out.stdout.strip().splitlines()[-1])
    assert found == {key: True for key in found} and len(found) == 15, found
