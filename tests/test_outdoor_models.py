"""The open places, the woods, the stone roads, the boat and the helicopter (the user's designs
of 2026-12-19) draw in every camera turn by day and by night, and stay cheap: a prop is drawn
once into an image, a second frame draws nothing new, and thousands of trees share a few images."""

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
        ["node", str(ROOT / "tests" / "js" / "outdoor.mjs"), str(ROOT / "app" / "web")],
        capture_output=True, text=True, timeout=60, check=False,
    )  # fmt: skip
    assert ran.returncode == 0, ran.stderr[-1500:]
    return json.loads(ran.stdout)


def test_every_open_place_draws_its_props_in_every_turn_by_day_and_night(report):
    assert report["failures"] == []
    assert set(report["items"]) == {
        "square", "market", "port", "park", "farm", "olive_grove", "graveyard",
    }  # fmt: skip
    assert all(n > 0 for n in report["items"].values())


def test_a_second_frame_of_the_same_view_draws_no_new_images(report):
    assert report["newImagesSecondFrame"] == 0


def test_the_woods_are_cone_trees_and_spruce_from_a_few_images(report):
    cones, spruces = report["kinds"]
    assert report["treeImages"] <= 8
    assert 0.4 < cones / (cones + spruces) < 0.6


def test_the_graveyard_has_a_headstone_for_each_burial(report):
    none, three, nine = report["graves"]
    assert three - none == 3 and nine - none == 9


def test_the_terrain_lays_the_open_places_ground(report):
    assert report["groundOps"] > 0


def test_close_in_the_quay_planks_are_drawn_sharp_over_the_terrain(report):
    assert report["deckFar"] == 0
    assert report["deckNear"] > 0


def test_the_boat_and_the_helicopter_draw_in_every_turn_and_heading(report):
    assert report["failures"] == []
    assert report["craft"] == 4 * 4 * 2


def test_a_pier_tile_draws_its_pilings_and_planks(report):
    assert report["pier"] > 0
