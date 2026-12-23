"""Plan 39, feature 11, as the user chose it: goats and hens at the Farm give milk and eggs when it
is worked, strays come on the boat to be adopted, Moba has a fox, and fishing trips can be lost."""

from __future__ import annotations

import json

from app.foundation.common_service import village_time
from app.foundation.database_service.repositories import bodies, events, items, jobs, world_state
from app.foundation.sim_settings_service import get_sim_settings_manager
from app.sim.turn_service import get_turn_manager
from app.world.animal_service import get_animal_manager
from app.world.animal_service.functions import farm, pets
from app.world.village_service import get_village_manager
from app.world.work_service import get_work_manager
from app.world.work_service.functions import trips
from tests.fakes import call

END = [call("end_turn", mood="fine", intention="carry on")]


def _morning(day: int) -> int:
    return village_time.round_at(day, farm.GIVE_HOUR)


async def _turn(world, slug: str, step, round_no: int) -> None:
    world.script[slug] = [[step], END]
    await get_turn_manager().run_turn(slug, "regular", round_no)


async def test_a_worked_farm_gives_milk_and_eggs_to_its_keeper_each_morning(world):
    keeper = jobs.keeper_of("farm")
    events.append(_morning(2) - 5, "worked", actor=keeper, place="farm", text="worked")
    await get_animal_manager().on_round(_morning(2))
    held = [i["kind"] for i in items.held(keeper)]
    assert held.count("milk") == 3 and held.count("egg") == 3


async def test_unfed_animals_stop_giving_and_in_the_end_one_is_lost(world):
    keeper = jobs.keeper_of("farm")
    for day in range(2, 9):
        await get_animal_manager().on_round(_morning(day))
    assert [i["kind"] for i in items.held(keeper)].count("milk") == 3  # only the first morning
    herd = farm.load()
    assert herd["goats"] + herd["hens"] < 9 and events.latest(5, kind="animal_lost")


async def test_moba_starts_with_an_unnamed_fox_and_names_it(world):
    await get_animal_manager().on_round(1)
    [fox] = pets.owned_by("moba")
    assert fox["kind"] == "fox" and fox["name"] is None
    assert "name_pet" in get_animal_manager().todo("moba")[0]
    await _turn(world, "moba", call("name_pet", name="Ember"), 2)
    assert pets.owned_by("moba")[0]["name"] == "Ember"


async def test_a_stray_from_the_boat_waits_at_the_harbour_to_be_adopted(world, monkeypatch):
    monkeypatch.setattr(pets, "STRAY_CHANCE", 1.0)
    morning = _morning(2)
    pets.on_round(morning, boat_in=True)
    [stray] = [p for p in pets.load() if not p["owner"]]
    assert stray["place"] == "port" and events.latest(3, kind="stray_arrived")
    bodies.update("odette", place="port")
    await _turn(world, "odette", call("adopt_pet", name="Biscuit"), morning)
    [mine] = pets.owned_by("odette")
    assert mine["name"] == "Biscuit" and pets.where(mine) == "port"
    bodies.update("odette", place="library")
    assert pets.where(pets.owned_by("odette")[0]) == "library"  # it goes where she goes


def test_a_stray_nobody_takes_goes_back_on_the_boat(world, monkeypatch):
    monkeypatch.setattr(pets, "STRAY_CHANCE", 1.0)
    pets.on_round(_morning(2), boat_in=True)
    pets.on_round(_morning(2) + pets.WAITS, boat_in=False)
    assert not [p for p in pets.load() if not p["owner"]]


def test_a_dead_owner_s_pet_mourns_at_the_grave_then_is_a_stray(world):
    pets.on_round(1, boat_in=False)
    bodies.update("moba", status="dead", health=0)
    pets.on_round(2, boat_in=False)
    [fox] = pets.load()
    assert pets.where(fox) == "graveyard" and events.latest(3, kind="pet_mourns")
    pets.on_round(2 + pets.MOURNS, boat_in=False)
    assert pets.load()[0]["owner"] is None


def test_a_pet_cheers_its_owner_while_they_are_together(world):
    pets.on_round(1, boat_in=False)
    bodies.update("moba", mood=40, status="awake")
    pets.on_round(2, boat_in=False)
    assert bodies.get("moba").mood == 41


async def test_a_fishing_trip_takes_three_and_brings_back_twice_the_pier(world, monkeypatch):
    monkeypatch.setattr(trips, "_storm", lambda _trip: False)
    for slug in ("rosa", "jonas", "silas"):
        bodies.update(slug, place="port")
        await _turn(world, slug, call("go_fishing"), 10)
    bodies.update("rex", place="port")
    world.script["rex"] = [[call("go_fishing")], END]
    await get_turn_manager().run_turn("rex", "regular", 10)
    assert len(trips.load()[0]["crew"]) == 3
    assert {"rosa", "jonas", "silas"} <= get_work_manager().working(11)  # no turns at sea
    trips.on_round(13)
    assert all(items.count(s, "fish") >= 1 for s in ("rosa", "jonas", "silas"))
    assert events.latest(3, kind="trip_back")


async def test_a_boat_lost_in_a_storm_is_searched_for_or_its_crew_drowns(world, monkeypatch):
    monkeypatch.setattr(trips, "_storm", lambda _trip: True)
    monkeypatch.setattr(trips, "LOSE_BOAT", 1.0)
    start = village_time.round_at(1, 14)
    bodies.update("rosa", place="port")
    await _turn(world, "rosa", call("go_fishing"), start)
    trips.on_round(start + trips.HOURS)
    assert bodies.get("rosa").status == "away" and events.latest(3, kind="boat_lost")
    monkeypatch.setattr(trips, "FIND", 1.0)
    bodies.update("rex", place="port")
    await _turn(world, "rex", call("search_sea"), start + 4)
    assert bodies.get("rosa").status == "awake" and events.latest(3, kind="crew_found")
    bodies.update("jonas", place="port")
    await _turn(world, "jonas", call("go_fishing"), start + 6)
    trips.on_round(start + 6 + trips.HOURS)
    trips.on_round(village_time.round_at(3, trips.DROWN_HOUR))
    assert bodies.get("jonas").is_dead


def test_a_new_world_has_its_herd_and_the_fox_before_the_first_hour(world):
    assert json.loads(world_state.get("farm_animals")) == farm.START
    assert [p["kind"] for p in pets.owned_by("moba")] == ["fox"]
    snap = get_village_manager().snapshot(include_map=False)["animals"]
    assert snap["farm"]["goats"] == 3 and snap["pets"][0]["owner"] == "moba"


def test_a_world_without_animals_gets_no_new_ones(world):
    get_sim_settings_manager().set_values({"ANIMALS": False})
    before = pets.load()
    get_animal_manager().settle(1)
    pets.on_round(1, boat_in=True)
    assert pets.load() == before
    assert farm.give(_morning(2), lambda *_a: None) == {}
