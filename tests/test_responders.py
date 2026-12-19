"""The Mainland's people, the zombies, the fire and the food crate (the user's designs of
2026-12-19) draw in every pose; a firefighter faces the fire from every camera turn; flames grow
with the fire and shine at night."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def report() -> dict:
    if shutil.which("node") is None:
        pytest.skip("needs Node")
    ran = subprocess.run(
        ["node", str(ROOT / "tests" / "js" / "responders.mjs"), str(ROOT / "app" / "web")],
        capture_output=True, text=True, timeout=60, check=False,
    )  # fmt: skip
    assert ran.returncode == 0, ran.stderr[-1500:]
    return json.loads(ran.stdout)


def test_every_responder_draws_standing_walking_working_and_firing(report):
    assert report["figures"] == 4 * 4 * 3


def test_a_firefighter_faces_the_fire_and_sprays_it_from_every_camera_turn(report):
    assert report["facing"] == [True] * 4
    assert report["working"] and report["streams"] == 4


def test_flames_grow_with_the_fire_and_shine_at_night(report):
    fire = report["fire"]
    assert fire["0"] == 0 < fire["10"] < fire["50"] < fire["100"]
    assert report["shines"] > 0 and report["light"] > 0


def test_a_zombie_draws_and_an_empty_food_crate_does_not(report):
    assert report["zombie"] > 0
    full, empty = report["crate"]
    assert full > 0 and empty == 0
