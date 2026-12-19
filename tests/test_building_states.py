"""Doc 35 section 5: building states (fine, worn, damaged, unsafe, ruinous, destroyed), the
wear floor, and the viewer drawing every style in every state."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from app.foundation.common_service import agents
from app.foundation.database_service.repositories import bodies, items, turns
from app.foundation.sim_settings_service import get_sim_settings_manager
from app.sim.turn_service import get_turn_manager
from app.world.village_service import get_village_manager
from app.world.village_service.functions import conditions
from tests.fakes import call

ROOT = Path(__file__).resolve().parent.parent
END = [call("end_turn", mood="fine", intention="carry on")]


def test_each_condition_has_its_state():
    found = [conditions.state(v) for v in (100, 75, 74, 50, 49, 25, 24, 10, 9, 1, 0)]
    assert found == ["fine", "fine", "worn", "worn", "damaged", "damaged", "unsafe", "unsafe",
                     "ruinous", "ruinous", "destroyed"]  # fmt: skip


def test_weather_never_wears_a_place_below_ten(world):
    conditions.set_value("market", 11)
    for _ in range(5):
        conditions.on_hour(["market"], "storm", midnight=True)
    assert conditions.get("market") == 10


def test_wear_does_not_raise_a_place_already_below_the_floor(world):
    conditions.set_value("market", 4)
    conditions.on_hour(["market"], "storm", midnight=True)
    assert conditions.get("market") == 4


def test_an_older_save_wears_down_to_zero_as_before(world):
    get_sim_settings_manager().set_values({"WEAR_FLOOR": 0})
    conditions.set_value("market", 2)
    conditions.on_hour(["market"], "storm", midnight=True)
    assert conditions.get("market") == 0
    get_sim_settings_manager().reset()


def test_fire_and_the_like_can_take_a_place_to_destroyed(world):
    village = get_village_manager()
    village.set_condition("library", 30)
    village.change_condition("library", -50)
    assert village.destroyed("library")


def test_a_place_below_ten_is_closed_but_a_broken_house_is_still_home(world):
    village = get_village_manager()
    village.set_condition("library", 9)
    village.set_condition("home_1", 0)
    shut = village.closed_now()
    assert "library" in shut and "home_1" not in shut


async def test_repair_is_refused_at_a_destroyed_place(world):
    get_village_manager().set_condition("workshop", 0)
    bodies.update("kodi", place="workshop")
    items.add("construction_material", "kodi")
    world.script["kodi"] = [[call("repair_place")], END]
    outcome = await get_turn_manager().run_turn("kodi", "regular", 3)
    with agents.use("kodi"):
        found = turns.calls_of(outcome.turn_id)[0]
    assert found["refused"] == 1 and "must be rebuilt" in found["result"]


def test_the_snapshot_sends_each_places_live_state(world):
    get_village_manager().set_condition("library", 40)
    live = get_village_manager().snapshot(include_map=False)["place_states"]["library"]
    assert live["condition"] == 40 and live["state"] == "damaged"
    assert live["fire"] == 0 and live["overgrowth"] == 0 and "open" in live


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_the_viewer_draws_every_style_in_every_state():
    out = subprocess.run(
        ["node", str(ROOT / "tests" / "js" / "wear.mjs"), str(ROOT / "app" / "web")],
        capture_output=True, text=True, timeout=60, check=False,
    )  # fmt: skip
    assert out.returncode == 0, out.stderr
    found = json.loads(out.stdout.strip().splitlines()[-1])
    assert found == {key: True for key in found} and len(found) == 5, (found, out.stderr)
