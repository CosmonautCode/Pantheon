"""Public works (the user's report of 2026-12-18): the Desk lists the buildings under contract,
the ones that really get built, and a joint project cannot be a building (a "New Bridge" that
could never stand)."""

from __future__ import annotations

import pytest

from app import defaults
from app.foundation.common_service import agents
from app.foundation.database_service.repositories import bodies, turns
from app.insight.inspect_service import get_inspect_manager
from app.sim.turn_service import get_turn_manager
from app.world.construction_service import get_construction_manager
from app.world.economy_service import get_economy_manager
from app.world.governance_service.functions import laws
from app.world.map_service.functions import custom, places, tiles
from tests.fakes import call

END = [call("end_turn", mood="fine", intention="carry on")]
KEY = "works-test"


@pytest.fixture
def own_map(world):
    """The world on a map of its own (a copy), so building sites may be added."""
    before = places.current().key
    custom.register(custom.to_data("lemnos").model_copy(update={"key": KEY, "builtin": False}))
    places.select(KEY)
    tiles.clear()
    yield world
    custom.unregister(KEY)
    places.select(before)
    tiles.clear()


def test_public_works_lists_the_buildings_under_contract(own_map):
    details = {"build": "fire_station", "villager": "kodi", "amount": 20}
    laws.enact({"kind": "construction", "id": 1, "text": "Build it.", "details": details}, 3)
    works = get_inspect_manager().town()["works"]
    assert works[0]["name"] == "Fire Station" and works[0]["status"] == "site"
    assert works[0]["foreman"] == "Kodi" and works[0]["wage"] == 20
    assert works[0]["hours"][1] > 0 and works[0]["material"][0] == 0


async def test_there_are_no_joint_projects_any_more(world):
    bodies.update("cyrus", place="square")
    world.script["cyrus"] = [END]
    await get_turn_manager().run_turn("cyrus", "regular", 2)
    gone = {"start_project", "contribute", "check_projects", "vandalise"}
    assert not gone & set(world.offered("cyrus"))
    assert "projects" not in get_inspect_manager().town()


async def _propose(world, slug: str, round_no: int) -> dict:
    bodies.update(slug, place="town_hall")
    ask = call("submit_proposal", kind="construction", text="A fire station",
                place="fire station", villager="Kodi", amount=20)  # fmt: skip
    world.script[slug] = [[ask], END]
    outcome = await get_turn_manager().run_turn(slug, "regular", round_no)
    with agents.use(slug):
        return turns.calls_of(outcome.turn_id)[0]


async def test_a_building_that_dips_into_the_reserve_is_warned_about_once(own_map):
    """The user's rule of 2026-12-18: warn, do not forbid. Again in a later hour, it is filed."""
    economy = get_economy_manager()
    economy.treasury_add(defaults.PUBLIC_WORKS_RESERVE + 100 - economy.treasury())  # €100 to spare
    first = await _propose(world=own_map, slug="cyrus", round_no=3)
    assert first["refused"] and "Warning" in first["result"]
    assert "€600 in reserve" in first["result"]
    again = await _propose(world=own_map, slug="cyrus", round_no=3)
    assert again["refused"]  # the same hour: still a warning
    later = await _propose(world=own_map, slug="cyrus", round_no=4)
    assert not later["refused"], later["result"]
    assert get_construction_manager().room() == 100
