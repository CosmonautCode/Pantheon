"""Desk page changes crossfade: from the last page, through a skeleton only when the page is
slow, and a fast run of clicks or a live refresh never leaves a half-faded page behind."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")


def test_desk_pages_crossfade_through_a_skeleton_and_the_last_click_wins():
    driver = ROOT / "tests" / "js" / "desk_fade.mjs"
    out = subprocess.run(
        ["node", str(driver), str(ROOT / "app" / "web")],
        capture_output=True, text=True, timeout=60, check=False,
    )  # fmt: skip
    assert out.returncode == 0, out.stderr
    found = json.loads(out.stdout.strip().splitlines()[-1])
    assert found == {key: True for key in found} and len(found) == 12, found
