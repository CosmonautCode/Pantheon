"""The Olive Grove and Press (doc 25 phase 3): a field on Lemonos and Mancia that starts vacant."""

from __future__ import annotations

import pytest

from app.foundation.database_service.repositories import bodies
from app.sim.turn_service import get_turn_manager
from app.world.item_service.functions import boat_trade, inventory
from app.world.map_service.functions import custom, places, tiles
from app.world.work_service import get_work_manager
from tests.fakes import call


@pytest.fixture
def lemnos():
    before = places.current().key
    places.select("lemnos")
    tiles.clear()
    yield
    places.select(before)
    tiles.clear()


def test_the_grove_stands_on_lemonos_and_mancia_and_is_optional_in_the_editor():
    for key in ("lemnos", "mancia"):
        assert "olive_grove" in {p.key for p in places.MAPS[key].places}
    grove = next(k for k in custom.kinds() if k["key"] == "olive_grove")
    assert grove["optional"] is True
    old = custom.to_data("lemnos")
    old = old.model_copy(update={"key": "old_lemnos", "builtin": False,
                                 "places": {k: v for k, v in old.places.items()
                                            if k != "olive_grove"}})  # fmt: skip
    assert custom.missing(old) == []
    assert "olive_grove" not in {p.key for p in custom.spec_of(old).places}


def test_the_grove_is_reached_by_name_only_where_it_exists(lemnos):
    assert places.resolve("the olive grove") == "olive_grove"
    places.select("halden")
    assert places.resolve("the olive grove") is None


async def test_the_olive_groves_keeper_picks_olives_and_presses_oil_that_the_boat_buys(
    world, usual_yield, lemnos
):
    get_work_manager().assign_job("jonas", "olive_grove", 1, "a test")  # plan 37: it starts vacant
    bodies.update("jonas", place="olive_grove", energy=80)
    for round_no in (2, 3, 4):
        world.script["jonas"] = [
            [call("work")],
            [call("end_turn", mood="fine", intention="carry on")],
        ]
        await get_turn_manager().run_turn("jonas", "regular", round_no)

    carried = inventory.carried("jonas")
    assert carried["olives"] == 4  # doc 35: two a shift
    assert carried["olive_oil"] == 2
    assert {"olives", "olive_oil"} <= set(boat_trade.EXPORTS)
