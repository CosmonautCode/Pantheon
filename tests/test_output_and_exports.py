"""Doc 35 section 10: more food and Workshop output, more exports and more export duty."""

from __future__ import annotations

import json

from app import defaults
from app.fleet.runtime_service.functions import numbers
from app.foundation.common_service import agents
from app.foundation.database_service.repositories import bodies, items, turns, world_state
from app.foundation.sim_settings_service import get_sim_settings_manager
from app.sim.turn_service import get_turn_manager
from app.world.economy_service import get_economy_manager
from app.world.village_service import get_village_manager
from app.world.work_service.functions import employment, shift
from tests.fakes import call

END = [call("end_turn", mood="fine", intention="carry on")]
NINE = 3  # 09:00 on day one


def _ready(slug: str, place: str) -> None:
    bodies.update(slug, place=place, energy=90, fullness=90)


def _held(slug: str, kind: str) -> int:
    return sum(1 for i in items.held(slug) if i["kind"] == kind)


def test_a_farm_shift_makes_six_of_the_crop(world, usual_yield):
    _ready("jonas", "farm")
    bodies.update("jonas", skills={})
    _, found = shift.play("jonas", "farm", NINE)
    assert "You made 6 " in found["note"]


def test_a_harbour_shift_makes_two_fish(world):
    _ready("rosa", "port")
    before = _held("rosa", "fish")
    shift.play("rosa", "port", NINE)
    assert _held("rosa", "fish") == before + 2


def test_a_skilled_workshop_hand_makes_three_parts(world):
    _ready("kodi", "workshop")  # Kodi has Crafting 2
    before = _held("kodi", "parts")
    shift.play("kodi", "workshop", NINE)
    assert _held("kodi", "parts") == before + 3


def test_every_third_workshop_shift_makes_a_finished_good_in_turn(world):
    made = [employment.goods_for("workshop", n, day=1) for n in range(9)]
    assert made[2] in employment.FINISHED and made[5] in employment.FINISHED
    assert made[2] != made[5] and made[0] == "parts" and made[1] == "construction_material"


def test_the_boat_buys_thirty_items_a_day_and_the_treasury_takes_ten_percent():
    rules = defaults.factory("ECON_RULES")
    assert rules["boat_buys"] == 30 and rules["export_duty"] == 10


async def test_an_export_pays_ten_percent_duty_to_the_treasury(world):
    economy = get_economy_manager()
    await get_village_manager().on_round(24)  # day 2, 06:00: the boat docks
    world_state.set_value("treasury", 100)
    _ready("kodi", "port")
    items.add("chair", "kodi")  # €8 on the island; the boat pays 80%: €6, duty €1
    world.script["kodi"] = [[call("sell_to_boat", item="chair")], END]
    outcome = await get_turn_manager().run_turn("kodi", "regular", 25)
    with agents.use("kodi"):
        assert turns.calls_of(outcome.turn_id)[0]["refused"] == 0
    assert economy.treasury() == 101


def test_an_older_save_keeps_the_old_output(world):
    world_state.set_value("numbers", "doc34")
    pinned = numbers.pin(populated=True)
    assert {"FARM_OUTPUT_PER_SHIFT", "SHIFT_OUTPUT", "FIRE_CHANCE"} <= set(pinned)
    assert defaults.FARM_OUTPUT_PER_SHIFT == 4 and defaults.SHIFT_OUTPUT["port"] == 1
    assert defaults.ECON_RULES["boat_buys"] == 12 and defaults.ECON_RULES["export_duty"] == 5
    assert defaults.FIRE_CHANCE == 0 and not defaults.WORKSHOP_FINISHED
    assert numbers.pin(populated=True) == []  # once only
    get_sim_settings_manager().reset()


def test_a_save_older_than_doc_34_gets_both_sets_of_old_numbers(world):
    world_state.set_value("numbers", "")
    numbers.pin(populated=True)
    assert defaults.MANIFEST["flour"] == 0 and defaults.FARM_OUTPUT_PER_SHIFT == 4
    assert defaults.ECON_RULES["wage"] == 5 and defaults.ECON_RULES["boat_buys"] == 12
    get_sim_settings_manager().reset()


def test_a_world_that_set_its_own_rules_keeps_them(world):
    world_state.set_value("numbers", "doc34")
    get_sim_settings_manager().set_values({"ECON_RULES": {"boat_buys": 20}})
    numbers.pin(populated=True)
    assert defaults.ECON_RULES["boat_buys"] == 20 and defaults.ECON_RULES["export_duty"] == 5
    get_sim_settings_manager().reset()


def test_a_new_world_is_marked_with_the_newest_numbers(world):
    assert world_state.get("numbers") == "doc39"
    assert json.loads(json.dumps(defaults.SHIFT_OUTPUT))["workshop"] == 2
