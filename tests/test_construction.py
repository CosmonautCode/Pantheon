"""Doc 35 section 2: the government builds places the island lacks (or rebuilds ruins) by
contract: a budget from the Treasury, a site the foreman picks, materials and paid work."""

from __future__ import annotations

import pytest

from app.foundation.common_service.models.tools import Refused
from app.foundation.database_service.repositories import bodies, events, items
from app.sim.turn_service import get_turn_manager
from app.world.construction_service import get_construction_manager
from app.world.construction_service.functions import (
    contracts,
    kinds,
    payments,
    place_add,
    sites,
    tools,
)
from app.world.economy_service import get_economy_manager
from app.world.governance_service.functions import laws
from app.world.map_service import get_map_manager
from app.world.map_service.functions import custom, places, tiles
from app.world.village_service import get_village_manager
from tests.fakes import call

KEY = "build-test"


@pytest.fixture
def own_map(world):
    """The world on a map of its own (a copy), so the map may change."""
    before = places.current().key
    data = custom.to_data("lemnos").model_copy(update={"key": KEY, "builtin": False})
    data = data.model_copy(update={"places": {k: v for k, v in data.places.items()
                                              if k != "library"}})  # fmt: skip
    custom.register(data)
    places.select(KEY)
    tiles.clear()
    yield data
    custom.unregister(KEY)
    places.select(before)
    tiles.clear()


def _open(kind: str = "library", foreman: str = "kodi") -> dict:
    laws.enact({"kind": "construction", "id": 1, "text": "Build it.",
                "details": {"build": kind, "villager": foreman, "amount": 16}}, 3)  # fmt: skip
    return contracts.active()[-1]


def _supply(contract: dict) -> dict:
    contract["have"]["construction_material"] = contract["need"]["construction_material"]
    contract["have"]["parts"] = contract["need"]["parts"]
    contracts.put(contract)  # test set-up: the materials are in
    return contract


def test_a_passed_proposal_opens_a_contract_paid_from_the_treasury(own_map):
    before = get_economy_manager().treasury()
    contract = _open()
    assert contract["status"] == "site" and len(contract["sites"]) == 3
    assert get_economy_manager().treasury() == before - contract["budget"]


def test_a_place_already_standing_cannot_be_built_again(own_map):
    with pytest.raises(Refused):
        get_construction_manager().check("market")


def test_a_destroyed_place_is_rebuilt_at_half_cost(own_map):
    half = kinds.budget(kinds.cost_of("workshop").half(), 14, 21)
    get_village_manager().set_condition("workshop", 0)
    assert get_construction_manager().check("workshop") == half


def test_a_world_on_a_built_in_map_cannot_build(world):
    with pytest.raises(Refused, match="cannot change"):
        get_construction_manager().check("radio_station")


def test_the_sites_are_free_land_with_plain_names(own_map):
    found = sites.find(5, 4)
    taken = {(x, y) for p in get_map_manager().places()
             for x in range(p.x, p.x + p.w) for y in range(p.y, p.y + p.h)}  # fmt: skip
    grid = get_map_manager().grid()
    for s in found:
        cells = {(x, y) for x in range(s["x"], s["x"] + 5) for y in range(s["y"], s["y"] + 4)}
        assert not cells & taken and all(grid[y][x] in '"T' for x, y in cells)
        assert " of " in s["name"]


def test_only_the_foreman_picks_the_site(own_map):
    contract = _open()
    with pytest.raises(Refused, match="Only the foreman"):
        contracts.choose_site(contract["id"], 1, "mira", 4)
    contracts.choose_site(contract["id"], 1, "kodi", 4)
    assert get_map_manager().place(f"site_{contract['id']}").kind == "site"


def test_work_stops_without_materials(own_map):
    contract = _open()
    contracts.choose_site(contract["id"], 1, "kodi", 4)
    with pytest.raises(Refused, match="needs more construction material"):
        payments.work_hour(contracts.get(contract["id"]), "mira", 5)


def test_a_delivery_is_paid_from_the_budget(own_map):
    contract = _open()
    bodies.update("mira", credits=0)
    taken = payments.deliver(contract, "mira", "parts", 2)
    assert taken == 2 and bodies.get("mira").credits == 6


def test_a_finished_place_stands_on_the_map_and_survives_a_reopen(own_map):
    contract = _open()
    contracts.choose_site(contract["id"], 1, "kodi", 4)
    contract = _supply(contracts.get(contract["id"]))
    line = ""
    while contracts.get(contract["id"])["status"] != "done":
        line = payments.work_hour(contracts.get(contract["id"]), "mira", 5)
    assert "is finished" in line and get_map_manager().place("library") is not None
    assert get_village_manager().condition("library") == 100
    assert get_map_manager().place(f"site_{contract['id']}") is None
    assert events.latest(5, kind="place_built")
    custom.register(own_map)  # the world is opened again from its copy on disk
    assert get_map_manager().place("library") is None
    custom.register(place_add.overlay(own_map))
    assert get_map_manager().place("library") is not None


def test_the_government_can_build_a_new_house(own_map):
    homes = len([p for p in get_map_manager().places() if p.kind == "home"])
    contract = _open("home")  # the proposal form turns "house" into "home"
    contracts.choose_site(contract["id"], 1, "kodi", 4)
    _supply(contracts.get(contract["id"]))
    while contracts.get(contract["id"])["status"] != "done":
        payments.work_hour(contracts.get(contract["id"]), "kodi", 5)
    assert len([p for p in get_map_manager().places() if p.kind == "home"]) == homes + 1


def test_the_overseer_can_build_at_once(own_map):
    assert "is finished" in get_construction_manager().build_now("radio_station", 3)
    assert get_map_manager().place("radio_station") is not None


def test_materials_carried_to_the_site_are_handed_over(own_map, world):
    contract = _open()
    contracts.choose_site(contract["id"], 1, "kodi", 4)
    bodies.update("mira", place=f"site_{contract['id']}", credits=0)
    for _ in range(2):
        items.add("construction_material", "mira")
    taken = payments.deliver(contracts.get(contract["id"]), "mira", "construction_material", 2)
    assert taken == 2


def test_the_overseer_places_a_building_on_the_tile_chosen(own_map):
    spot = sites.find(6, 5)[0]
    line = get_construction_manager().build_now("helipad", 3, at=(spot["x"], spot["y"]))
    pad = get_map_manager().place("helipad")
    assert (pad.x, pad.y, pad.w, pad.h) == (spot["x"], spot["y"], 6, 5) and "It stands" in line


def test_a_tile_that_is_not_free_is_refused(own_map):
    market = get_map_manager().place("market")
    with pytest.raises(Refused, match="cannot stand there"):
        get_construction_manager().build_now("helipad", 3, at=(market.x, market.y))
    assert get_map_manager().place("helipad") is None


def test_the_overseer_page_lists_what_can_be_raised_with_its_size(own_map):
    found = {b["key"]: b for b in get_construction_manager().buildable()}
    assert found["home"]["w"] == 3 and "library" in found and "market" not in found
    assert found["helipad"]["w"] == 6 and found["helipad"]["h"] == 5


async def test_buildable_places_lists_only_what_can_be_built_and_how_to_start_it(own_map):
    text = await tools.buildable_places(None)
    assert "library" in text and "helipad" in text and "submit_proposal" in text
    assert '(place "market")' not in text  # it stands: not on the list
    _open("library")
    text = await tools.buildable_places(None)
    assert "Being built now: #" in text and '(place "library")' not in text


async def test_crash_is_offered_buildable_places_wherever_he_is(world):
    world.script["crash"] = [[call("end_turn", mood="calm", intention="plan the helipad")]]
    await get_turn_manager().run_turn("crash", "regular", 2)
    assert "buildable_places" in world.offered("crash")
