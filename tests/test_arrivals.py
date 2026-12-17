"""Doc 34 section 3: the Overseer revives the dead and brings newcomers; houses and sharing."""

from __future__ import annotations

import pytest

from app.fleet.library_service import AgentData, get_library_manager
from app.fleet.runtime_service import get_runtime_manager
from app.foundation.common_service import agents
from app.foundation.database_service.repositories import bodies, events, offers
from app.sim.narrator_service import get_narrator_manager
from app.sim.turn_service import get_turn_manager
from app.world.economy_service.functions import payroll
from app.world.needs_service import get_needs_manager
from app.world.village_service import get_village_manager
from app.world.village_service.functions import housing
from tests.fakes import call

END = [call("end_turn", mood="fine", intention="carry on")]


def _kill(slug: str) -> None:
    bodies.update(slug, health=0)
    get_needs_manager().die(bodies.get(slug), 3, "their health gave out")


def _ines(settings) -> str:
    get_library_manager().save_agent(settings.LIBRARY_DIR, AgentData(
        slug="ines", name="Ines Varga", role="a travelling potter",
        persona="A quiet potter who came over from the mainland to start again."))  # fmt: skip
    return "ines"


def test_a_revived_villager_appears_at_the_graveyard_and_the_village_hears_of_it(world):
    _kill("vince")
    assert {"slug": "vince", "name": bodies.get("vince").name, "role": bodies.get("vince").role} \
        in get_narrator_manager().dead()  # fmt: skip
    get_narrator_manager().revive("vince")
    vince = bodies.get("vince")
    assert not vince.is_dead and vince.place == "graveyard" and vince.health == 60
    assert vince.home == 14  # nobody took the house
    told = events.latest(5, kind="revived")[-1]
    assert "Statue of Themis" in told["text"] and told["data"]["reach"] == "village"
    memory = events.latest(5, kind="revived_memory")[-1]
    assert memory["target"] == "vince" and not memory["public"]


def test_reviving_a_living_villager_is_refused(world):
    with pytest.raises(ValueError):
        get_narrator_manager().revive("mira")


def test_reviving_after_the_end_lets_the_world_play_again(world):
    for body in bodies.all_bodies():
        if not agents.is_player(body.slug):
            _kill(body.slug)
    assert get_turn_manager().check_ending(10)
    get_narrator_manager().revive("mira")
    assert get_turn_manager().ending() is None


def test_a_newcomer_from_the_library_arrives_on_the_pier_and_takes_an_empty_house(world, settings):
    slug = _ines(settings)
    assert slug in [c["slug"] for c in get_runtime_manager().newcomers(settings)]
    empty = get_village_manager().empty_houses()
    found = get_runtime_manager().bring_newcomer(settings, slug)
    ines = bodies.get(slug)
    assert found["home"] == empty[0] == ines.home and ines.place == "port"
    assert ines.credits == 20 and slug in agents.slugs()
    assert events.latest(5, kind="newcomer_arrived")
    assert get_village_manager().snapshot(include_map=False)["boat"]  # the charter boat
    with pytest.raises(ValueError):
        get_runtime_manager().bring_newcomer(settings, slug)


def test_a_newcomer_who_finds_no_home_in_two_days_leaves_by_boat(world, settings):
    village = get_village_manager()
    for house in village.empty_houses():  # fill the island
        bodies.update("mira", home=house)
    village.move_in("rex", 0, 10)  # Rex loses his house
    assert housing.leave_if_overdue(40, boat_in=True) == []  # not two days yet
    assert housing.leave_if_overdue(58, boat_in=False) == []  # no boat yet
    assert housing.leave_if_overdue(58, boat_in=True) == ["rex"]
    assert bodies.get("rex").status == "away"
    assert events.latest(3, kind="left_island")


async def test_sharing_a_house_splits_the_upkeep(world):
    village = get_village_manager()
    village.move_in("rex", 0, 2)
    bodies.update("rex", place="clinic", credits=20)
    bodies.update("mira", place="clinic", credits=20)
    world.script["rex"] = [[call("ask_to_share_home", villager="Mira", euros=7)], END]
    await get_turn_manager().run_turn("rex", "regular", 2)
    offer_id = offers.open_for("mira")[0]["id"]
    world.script["mira"] = [[call("accept", offer_id=offer_id)], END]
    await get_turn_manager().run_turn("mira", "regular", 3)
    assert bodies.get("rex").home == bodies.get("mira").home == 1
    assert bodies.get("mira").credits == 27
    payroll._upkeep(4)
    assert bodies.get("mira").credits == 26 and bodies.get("rex").credits == 12
