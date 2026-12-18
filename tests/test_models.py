"""The detailed models (the user's designs of 2026-12-18): a new agent gets a villager look made
from its slug, colour and role, the same every time, and the cast keeps its own."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_a_new_agent_gets_a_look_from_its_role_and_keeps_it():
    out = subprocess.run(
        ["node", str(ROOT / "tests" / "js" / "cast.mjs"), str(ROOT / "app" / "web")],
        capture_output=True, text=True, timeout=60, check=False,
    )  # fmt: skip
    assert out.returncode == 0, out.stderr
    found = json.loads(out.stdout.strip().splitlines()[-1])
    assert found == {key: True for key in found} and len(found) == 5, found
