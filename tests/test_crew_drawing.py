"""Doc 35: in the viewer a helicopter lands, its crew of four walks to the job along the paths, and
it waits for them before it flies off. Every held item, pose and boarded window draws."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.skipif(shutil.which("node") is None, reason="needs Node")
def test_a_helicopter_waits_for_its_crew_and_then_flies_home():
    ran = subprocess.run(
        ["node", str(ROOT / "tests" / "js" / "crew.mjs"), str(ROOT / "app" / "web")],
        capture_output=True, text=True, timeout=60, check=False,
    )  # fmt: skip
    assert ran.returncode == 0, ran.stderr[-1500:]
    found = json.loads(ran.stdout)
    assert found["outWhileFlying"] == 0 and found["flying"]
    assert found["outAfterLanding"] == 4 and found["waits"]
    assert found["walking"] and found["arrived"] and found["stillThere"]
    assert found["crewAboard"] and found["noseFirst"] and found["gone"]
    assert found["facing"]  # a villager faces the way they walk, not the camera's moves
