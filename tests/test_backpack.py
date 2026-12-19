from __future__ import annotations

import pytest

from app.foundation.common_service.models.tools import Refused
from app.foundation.database_service.repositories import bodies, items, metric_flows
from app.sim.turn_service import get_turn_manager
from app.world.item_service.functions import inventory
from app.world.village_service import get_village_manager
from tests.fakes import call


def test_jonas_starts_with_a_backpack_and_fifteen_carry_slots(world):
    assert items.count("jonas", "backpack") == 1
    assert inventory.carry_limit("jonas") == 15
    assert items.count("rosa", "backpack") == 1
    assert inventory.carry_limit("rosa") == 15
    assert get_village_manager().market_stock()["backpack"] == 1

    backpack_id = items.take_one("jonas", "backpack")
    assert backpack_id is not None
    items.move(backpack_id, "jonas", "home")
    assert inventory.carry_limit("jonas") == 10
    items.move(backpack_id, "jonas", "hand")
    assert inventory.carry_limit("jonas") == 15

    assert inventory.grant("jonas", "book", 17) == 12
    assert items.count("jonas") == 15
    with pytest.raises(Refused, match="15 items"):
        inventory.grant("jonas", "book")

    assert inventory.grant("mira", "book", 8) == 8
    assert items.count("mira") == 10
    assert inventory.grant("mira", "backpack") == 1
    assert inventory.carry_limit("mira") == 15


async def test_jonas_farms_until_his_fifteen_slots_are_full(world, usual_yield):
    bodies.update("jonas", place="farm", energy=80, skills={})
    for round_no in (2, 3, 4):
        world.script["jonas"] = [
            [call("work")],
            [call("end_turn", mood="fine", intention="carry on")],
        ]
        await get_turn_manager().run_turn("jonas", "regular", round_no)

    carried = inventory.carried("jonas")
    made = {k: carried.get(k, 0) for k in ("apple", "vegetables", "flour")}
    assert made["apple"] == 7 and made["vegetables"] == 6  # doc 35: six a shift, one carried
    assert made["flour"] == 0  # his 15 slots are full: the flour does not fit
    assert sum(metric_flows.for_round(r)["food_produced"] for r in (2, 3, 4)) == 12


async def test_orchard_harvest_makes_six_apples_plus_farming_skill(world, usual_yield):
    bodies.update("jonas", place="farm", energy=80)
    world.script["jonas"] = [
        [call("harvest")],
        [call("end_turn", mood="fine", intention="carry on")],
    ]

    await get_turn_manager().run_turn("jonas", "regular", 2)

    assert inventory.carried("jonas")["apple"] == 9  # doc 35: six, his skill, one carried
    assert metric_flows.for_round(2)["food_produced"] == 8
