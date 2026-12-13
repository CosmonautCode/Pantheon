"""The Kettle's cook serves from the shelf, not from her hands: her prompt says how, and a
refused offer or gift of shelf food tells her to use buy_meal."""

from __future__ import annotations

from app.foundation.common_service import agents
from app.foundation.database_service.repositories import bodies, items, turns
from app.sim.turn_service import get_turn_manager
from app.sim.turn_service.functions import facts
from tests.fakes import call

END = [call("end_turn", mood="fine", intention="carry on")]


async def _calls(world, slug: str, *steps) -> list[dict]:
    world.script[slug] = [*[[s] for s in steps], END]
    outcome = await get_turn_manager().run_turn(slug, "regular", 4)
    with agents.use(slug):
        return turns.calls_of(outcome.turn_id)


def _at_the_kettle() -> None:
    bodies.update("tilly", place="cafe", credits=0)
    bodies.update("mira", place="cafe", credits=0, fullness=20)
    items.add("soup", "tilly", held_in="shop")


async def test_an_offer_of_shelf_food_is_refused_with_how_to_serve_it(world):
    _at_the_kettle()
    first = (await _calls(world, "tilly", call("offer", villager="Mira", give="1 soup")))[0]
    assert first["refused"] == 1
    assert "Kettle's shelf, not in your hands" in first["result"]
    assert "buy_meal" in first["result"]


async def test_a_gift_of_shelf_food_is_refused_with_how_to_serve_it(world):
    _at_the_kettle()
    first = (await _calls(world, "tilly", call("give_item", villager="Mira", item="soup")))[0]
    assert first["refused"] == 1 and "buy_meal" in first["result"]


async def test_food_nobody_has_on_a_shelf_gets_the_plain_refusal(world):
    bodies.update("rex", place="cafe")
    bodies.update("mira", place="cafe")
    first = (await _calls(world, "rex", call("offer", villager="Mira", give="1 soup")))[0]
    assert first["refused"] == 1 and "shelf" not in first["result"]


async def test_the_cook_feeds_a_villager_from_the_shelf_for_free(world):
    _at_the_kettle()
    await _calls(world, "tilly", call("buy_meal", for_villager="Mira"))
    assert bodies.get("mira").fullness >= 60 and bodies.get("tilly").credits == 0
    assert not items.held("tilly", "shop")


def test_the_cook_is_told_the_shelf_is_served_with_buy_meal(world):
    _at_the_kettle()
    cook, guest = facts.facts(bodies.get("tilly")), facts.facts(bodies.get("mira"))
    assert "You run the Kettle" in cook and "cannot offer or give it" in cook
    assert "for_villager" in cook
    assert "You run the Kettle" not in guest and "use buy_meal" in guest
