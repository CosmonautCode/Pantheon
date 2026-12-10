"""The Viewer page over a long run: the live turn panels, their map and the feed's duplicate
check stay at a fixed size, so the window does not grow for days on end."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")


def test_the_viewer_keeps_a_fixed_number_of_turns_and_event_ids_after_thousands():
    driver = ROOT / "tests" / "js" / "panels_long_run.mjs"
    out = subprocess.run(
        ["node", str(driver), str(ROOT / "app" / "web")],
        capture_output=True, text=True, timeout=60, check=False,
    )  # fmt: skip
    assert out.returncode == 0, out.stderr
    found = json.loads(out.stdout.strip().splitlines()[-1])
    assert found == {key: True for key in found} and len(found) == 6, found
