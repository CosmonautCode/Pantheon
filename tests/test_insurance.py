"""Doc 35 G13: fire insurance at the Bank."""

from __future__ import annotations

from app.foundation.common_service import agents
from app.foundation.database_service.repositories import bodies, events, turns, world_state
from app.sim.turn_service import get_turn_manager
from app.world.disaster_service.functions import fire, insurance
from app.world.village_service import get_village_manager
from tests.fakes import call

END = [call("end_turn", mood="fine", intention="carry on")]
SEED = 7


async def _insure(world, slug: str, place: str) -> dict:
    bodies.update(slug, place="bank", credits=50)
    world.script[slug] = [[call("insure", place=place)], END]
    outcome = await get_turn_manager().run_turn(slug, "regular", 3)
    with agents.use(slug):
        return turns.calls_of(outcome.turn_id)[0]


async def test_a_villager_insures_their_house_and_pays_the_first_premium(world):
    home = bodies.get("kodi").home_place
    found = await _insure(world, "kodi", home)
    assert found["refused"] == 0 and home in insurance.policies()
    assert bodies.get("kodi").credits == 50 - 3  # 2% of €150


async def test_nobody_insures_a_building_that_is_not_theirs(world):
    found = await _insure(world, "kodi", "library")
    assert found["refused"] == 1


async def test_a_burnt_house_pays_the_share_the_fire_destroyed(world):
    home = bodies.get("kodi").home_place
    await _insure(world, "kodi", home)
    get_village_manager().set_condition(home, 80)
    fire.start(home, 50, 4, "chance")
    get_village_manager().set_condition(home, 20)
    before = bodies.get("kodi").credits
    fire.stop(home, 5, "put out")
    assert bodies.get("kodi").credits == before + 90  # 60% of €150
    assert events.latest(5, kind="insurance_paid")


async def test_arson_by_the_insured_pays_nothing_and_is_fraud(world):
    home = bodies.get("kodi").home_place
    await _insure(world, "kodi", home)
    get_village_manager().set_condition(home, 80)
    fire.start(home, 50, 4, "arson", actor="kodi")
    get_village_manager().set_condition(home, 20)
    before = bodies.get("kodi").credits
    fire.stop(home, 5, "put out")
    assert bodies.get("kodi").credits == before
    assert events.latest(5, kind="fraud")


async def test_a_premium_that_cannot_be_paid_ends_the_cover(world):
    home = bodies.get("kodi").home_place
    await _insure(world, "kodi", home)
    bodies.update("kodi", credits=0)
    monday_seven = 7 * 24 + 1  # day 8 (a Monday), 07:00
    insurance.on_round(monday_seven)
    assert home not in insurance.policies()


async def test_the_bank_pays_only_what_its_reserve_holds(world):
    home = bodies.get("kodi").home_place
    await _insure(world, "kodi", home)
    world_state.set_value("bank_cash", 20)
    get_village_manager().set_condition(home, 100)
    fire.start(home, 50, 4, "chance")
    get_village_manager().set_condition(home, 0)
    before = bodies.get("kodi").credits
    fire.stop(home, 5, "burnt out")
    assert bodies.get("kodi").credits == before + 20
    assert "could not pay it all" in events.latest(5, kind="insurance_paid")[-1]["text"]
