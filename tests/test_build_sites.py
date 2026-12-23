"""Building sites say what they are for (the user's report of 2026-12-23): two sites were both
"the building site", villagers could not find the Fire Station's, and once its materials were in
nobody worked on it, because no line said that only work was left."""

from __future__ import annotations

import pytest

from app.foundation.common_service.models.tools import Refused, TurnRun
from app.foundation.database_service.repositories import bodies, items
from app.sim.turn_service import get_turn_manager
from app.world.construction_service import get_construction_manager
from app.world.construction_service.functions import contracts, payments, place_add, tools
from app.world.governance_service.functions import laws
from app.world.map_service import get_map_manager
from app.world.map_service.functions import custom, places, tiles
from tests.fakes import call

KEY = "site-names-test"


@pytest.fixture
def own_map(world):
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


def _site(kind: str) -> dict:
    laws.enact({"kind": "construction", "id": 1, "text": "Build it.",
                "details": {"build": kind, "villager": "kodi", "amount": 16}}, 3)  # fmt: skip
    contract = contracts.active()[-1]
    return contracts.choose_site(contract["id"], 1, "kodi", 4)


def _supply(contract: dict) -> dict:
    contract["have"]["construction_material"] = contract["need"]["construction_material"]
    contract["have"]["parts"] = contract["need"]["parts"]
    contracts.put(contract)  # test set-up: the materials are in
    return contract


class _Ctx:
    def __init__(self, deps: TurnRun) -> None:
        self.deps = deps


def _run(slug: str, place: str) -> _Ctx:
    return _Ctx(
        TurnRun(
            slug=slug,
            round=5,
            turn_id=1,
            kind="regular",
            calls_left=9,
            minutes_left=60,
            place=place,
        )
    )


def test_each_site_is_called_after_what_will_stand_there(own_map):
    library, radio = _site("library"), _site("radio_station")
    maps = get_map_manager()
    first, second = maps.place(library["site"]), maps.place(radio["site"])
    assert first.name == "the Library building site"
    assert second.name == "the Radio Station building site"
    assert library["chosen"]["name"] in first.blurb


def test_a_site_is_found_by_what_will_stand_there(own_map):
    radio = _site("radio_station")
    assert places.resolve("the radio station") == radio["site"]
    assert places.resolve("Radio Station building site") == radio["site"]


def test_sites_keep_their_names_when_another_is_finished_and_after_a_reopen(own_map):
    library, radio = _site("library"), _site("radio_station")
    contract = _supply(contracts.get(library["id"]))
    while contracts.get(contract["id"])["status"] != "done":
        payments.work_hour(contracts.get(contract["id"]), "mira", 5)
    assert get_map_manager().place(radio["site"]).name == "the Radio Station building site"
    custom.register(place_add.overlay(own_map))  # the world is opened again
    get_construction_manager().name_sites()
    assert get_map_manager().place(radio["site"]).name == "the Radio Station building site"


async def test_contracts_say_where_each_site_is_and_that_only_work_is_left(own_map):
    library = _supply(contracts.get(_site("library")["id"]))
    text = await tools.check_contracts(None)
    assert "at the Library building site" in text and library["chosen"]["name"] in text
    assert "only work is left" in text and "build_here" in text


async def test_a_full_site_tells_the_deliverer_to_build_instead(own_map):
    library = _supply(contracts.get(_site("library")["id"]))
    items.add("parts", "mira")
    with pytest.raises(Refused, match="build_here"):
        await tools.deliver_materials(_run("mira", library["site"]), "parts", 1)


async def test_away_from_a_site_the_refusal_says_where_the_sites_are(own_map):
    _site("library")
    with pytest.raises(Refused, match="Go to one first: the Library building site"):
        await tools.build_here(_run("mira", "market"))


async def test_villagers_away_from_the_site_are_offered_the_build_tools(own_map, world):
    _site("library")
    bodies.update("mira", place="market")
    world.script["mira"] = [[call("end_turn", mood="calm", intention="go and build")]]
    await get_turn_manager().run_turn("mira", "regular", 5)
    assert {"build_here", "deliver_materials"} <= set(world.offered("mira"))
