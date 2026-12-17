"""The agent editor keeps its panel: saving, making or deleting an agent updates the list, the
form and the buttons, and never redraws the whole page (no flash, the list keeps its place)."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")


def test_saving_making_and_deleting_an_agent_never_redraws_the_panel():
    out = subprocess.run(
        ["node", str(ROOT / "tests" / "js" / "agentedit.mjs"), str(ROOT / "app" / "web")],
        capture_output=True, text=True, timeout=60, check=False,
    )  # fmt: skip
    assert out.returncode == 0, out.stderr
    found = json.loads(out.stdout.strip().splitlines()[-1])
    assert found == {key: True for key in found} and len(found) == 3, found
