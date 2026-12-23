"""Doc 35 section 1: the Anchor (the Tavern) serves food, and its keeper cooks there."""

from __future__ import annotations

from app import defaults
from app.foundation.common_service import agents
from app.foundation.database_service.repositories import bodies, items, turns, world_state
from app.foundation.sim_settings_service import get_sim_settings_manager
from app.sim.turn_service import get_turn_manager
from app.world.economy_service import get_economy_manager
from app.world.item_service.functions import menu_price, shop_tools
from tests.fakes import call

END = [call("end_turn", mood="fine", intention="carry on")]
NOON = 12  # the Tavern opens at noon on day one


async def _act(world, slug: str, *parts, round_no: int = NOON) -> list[dict]:
    world.script[slug] = [list(parts), END]
    outcome = await get_turn_manager().run_turn(slug, "regular", round_no)
    with agents.use(slug):
        return turns.calls_of(outcome.turn_id)


def _keeper() -> str:
    keeper = get_economy_manager().shop_owner("tavern")
    assert keeper, "the Tavern has a keeper"
    return keeper


def _clear_shelf(slug: str) -> None:
    for item in items.held(slug, "shop"):
        items.move(item["id"], None, "gone")


def test_a_new_world_opens_with_food_on_the_tavern_shelf(world):
    shop_tools.seed_shelves()  # the first round does this
    shelf = {i["kind"] for i in items.held(_keeper(), "shop")}
    assert {kind for kind, _ in defaults.TAVERN_STOCK} <= shelf


async def test_a_villager_buys_a_meal_at_the_tavern_and_the_keeper_is_paid(world):
    keeper = _keeper()
    shop_tools.seed_shelves()
    bodies.update(keeper, place="tavern", credits=0)
    bodies.update("mira", place="tavern", credits=20, fullness=30)
    found = await _act(world, "mira", call("buy_meal"))
    assert found[0]["refused"] == 0 and "stew" in found[0]["result"]
    economy = get_economy_manager()
    assert economy.means(economy.payer(keeper)) > 0 and bodies.get("mira").fullness > 30


async def test_an_empty_tavern_kitchen_refuses_a_meal(world):
    keeper = _keeper()
    _clear_shelf(keeper)
    bodies.update("mira", place="tavern", credits=20)
    found = await _act(world, "mira", call("buy_meal"))
    assert found[0]["refused"] == 1 and "The Anchor's kitchen is empty" in found[0]["result"]


async def test_the_tavern_keeper_cooks_onto_the_tavern_shelf(world):
    keeper = _keeper()
    _clear_shelf(keeper)
    bodies.update(keeper, place="tavern")
    items.add("fish", keeper)
    items.add("vegetables", keeper)
    found = await _act(world, keeper, call("cook", dish="stew"))
    assert found[0]["refused"] == 0 and "the Anchor's shelf" in found[0]["result"]
    assert items.count(keeper, "stew", "shop") >= 1


async def test_a_guest_cannot_cook_at_the_tavern(world):
    bodies.update("mira", place="tavern")
    items.add("flour", "mira")
    found = await _act(world, "mira", call("cook", dish="bread"))
    assert found[0]["refused"] == 1


def test_the_tavern_meal_price_follows_its_shelf(world):
    keeper = _keeper()
    _clear_shelf(keeper)
    for _ in range(2):
        items.add("fish", keeper, held_in="shop")  # €3 each
    menu_price.update()
    assert world_state.get_int("meal_cost_tavern", 0) == 5  # €3 + €1.50, rounded


def test_an_older_save_gets_no_tavern_stock(world):
    keeper = _keeper()
    _clear_shelf(keeper)
    world_state.set_value("shelves_seeded", "")
    get_sim_settings_manager().set_values({"TAVERN_STOCK": []})
    shop_tools.seed_shelves()
    assert items.held(keeper, "shop") == []
    get_sim_settings_manager().reset()
