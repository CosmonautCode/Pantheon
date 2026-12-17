"""Food on the island reaches hungry people: hints follow the real stock, the Market is plainly
the trader's stall, shopkeepers eat their own stock, and the Anchor's drinks are counted."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from app.fleet.runtime_service.functions import wiring
from app.foundation.common_service import agents
from app.foundation.database_service.repositories import bodies, items, turns, world_state
from app.insight.inspect_service.functions import place_view
from app.mind.social_service.functions import layers
from app.sim.turn_service import get_turn_manager
from app.sim.turn_service.functions import extras, facts
from app.world.economy_service import get_economy_manager
from app.world.item_service import get_item_manager
from app.world.map_service import get_map_manager
from app.world.village_service import get_village_manager
from tests.fakes import call

ROOT = Path(__file__).resolve().parent.parent
END = [call("end_turn", mood="fine", intention="carry on")]
TEN = 4  # 10:00 on day one


@pytest.fixture(autouse=True)
def _clear_skies(world):
    get_map_manager().set_weather("clear", 0, 48)


async def _act(world, slug: str, *parts, round_no: int = TEN) -> list[dict]:
    world.script[slug] = [[p] for p in parts] + [END]
    outcome = await get_turn_manager().run_turn(slug, "regular", round_no)
    with agents.use(slug):
        return turns.calls_of(outcome.turn_id)


def _stall(**stock: int) -> None:
    get_village_manager().set_market_stock(stock)


def _hungry(slug: str, place: str, credits: int, fullness: int = 5) -> None:
    for held_in in ("hand", "home", "shop"):
        for item in items.held(slug, held_in):
            items.move(item["id"], None, "gone")
    bodies.update(slug, place=place, credits=credits, fullness=fullness)


def test_a_hungry_villager_is_sent_to_the_stall_and_not_to_an_empty_kitchen(world):
    _hungry("mira", "clinic", 10)
    _stall(apple=5, fish=2)
    line = get_item_manager().urgent_todo("mira", TEN)[0]
    assert "Silas's stall at the Market sells fish" in line and "apple €" in line
    assert "Kettle" not in line
    items.add("stew", "tilly", held_in="shop")
    assert "the Kettle has 1 hot meals" in get_item_manager().urgent_todo("mira", TEN)[0]


def test_a_villager_without_money_is_told_to_find_work_or_ask(world):
    _hungry("mira", "clinic", 0)
    _stall(fish=2)
    assert "look for paid work" in get_item_manager().urgent_todo("mira", TEN)[0]


def test_an_empty_kettle_never_says_a_meal_can_be_bought(world):
    _hungry("mira", "cafe", 10)
    text = facts.facts(bodies.get("mira"))
    assert "no meals here now" in text and "buy_meal" not in text


def test_the_market_is_the_traders_stall_and_the_others_there_are_shoppers(world):
    _hungry("mira", "market", 10)
    _stall(apple=5)
    text = facts.facts(bodies.get("mira"))
    assert "The Market is Silas's stall" in text and "shoppers like you" in text
    assert "buy food from the stall now" in text


async def test_asking_a_shopper_for_food_the_stall_sells_points_to_the_stall(world):
    _hungry("mira", "market", 10, fullness=50)
    bodies.update("rex", place="market")
    _stall(apple=5)
    food = call("ask", villager="Rex", question="Do you have any food?")
    watch = call("ask", villager="Rex", question="How is the watch?")
    first, second = (await _act(world, "mira", food, watch))[:2]
    assert "Silas's stall here sells apple" in first["result"]
    assert "stall" not in second["result"]


async def test_cash_is_not_locked_in_an_offer_for_goods_the_stall_sells(world):
    _hungry("mira", "market", 20, fullness=50)
    _stall(fish=3)
    found = await _act(world, "mira", call("offer", villager="market", give="€20", want="5 fish"))
    assert found[0]["refused"] and "buy_item" in found[0]["result"]
    assert bodies.get("mira").credits == 20


async def test_several_are_bought_in_one_go_and_the_money_balances(world):
    _hungry("mira", "market", 10, fullness=50)
    _stall(apple=8)
    before = get_economy_manager().money_supply()["total"]
    await _act(world, "mira", call("buy_item", item="apple", count=4))
    assert get_item_manager().carried("mira") == {"apple": 4}
    assert get_village_manager().market_stock()["apple"] == 4
    assert bodies.get("mira").credits == 6
    assert get_economy_manager().money_supply()["total"] == before


async def test_someone_starving_eats_what_they_buy_until_full_and_keeps_the_rest(world):
    _hungry("mira", "market", 30)
    _stall(fish=10)
    await _act(world, "mira", call("buy_item", item="food", count=5))
    assert bodies.get("mira").fullness == 80  # 5, then three fish of 25
    assert get_item_manager().carried("mira") == {"fish": 2}


async def test_a_starving_cook_keeps_the_ingredients(world):
    _hungry("tilly", "market", 30)
    _stall(fish=5)
    await _act(world, "tilly", call("buy_item", item="fish", count=2))
    assert get_item_manager().carried("tilly") == {"fish": 2}


async def test_buying_stops_when_the_money_runs_out(world):
    _hungry("mira", "market", 2, fullness=50)
    _stall(apple=8)
    found = await _act(world, "mira", call("buy_item", item="apple", count=5))
    assert not found[0]["refused"] and "stopped" in found[0]["result"]
    assert get_item_manager().carried("mira") == {"apple": 2} and bodies.get("mira").credits == 0


async def test_full_hands_cost_no_money_and_no_goods(world):
    _hungry("mira", "market", 10, fullness=50)
    for _ in range(10):
        items.add("parts", "mira")
    _stall(fish=5)
    found = await _act(world, "mira", call("buy_item", item="fish"))
    assert found[0]["refused"] and "hands are full" in found[0]["result"]
    assert bodies.get("mira").credits == 10 and get_village_manager().market_stock()["fish"] == 5


async def test_the_trader_eats_and_takes_from_the_stall_for_free(world):
    _hungry("silas", "market", 0)
    _stall(fish=5)
    await _act(world, "silas", call("eat"), call("buy_item", item="fish", count=2, eat_now=False))
    assert bodies.get("silas").fullness == 30 and bodies.get("silas").credits == 0
    assert get_item_manager().carried("silas") == {"fish": 2}
    assert get_village_manager().market_stock()["fish"] == 2


async def test_a_guest_cannot_eat_from_the_stall_for_free(world):
    _hungry("mira", "market", 0)
    _stall(fish=5)
    assert (await _act(world, "mira", call("eat", item="fish")))[0]["refused"]
    assert get_village_manager().market_stock()["fish"] == 5


async def test_the_cook_stocks_several_at_once(world):
    _hungry("tilly", "cafe", 0, fullness=50)
    for _ in range(4):
        items.add("bread", "tilly")
    await _act(world, "tilly", call("stock_shelf", item="bread", count=10))
    assert items.count("tilly", "bread", "shop") == 4


async def test_hunger_and_an_empty_shelf_survive_a_long_to_do(world):
    _hungry("tilly", "cafe", 50)
    _stall(fish=5, flour=4)
    wiring.wire()
    asked = [f"Villager {n} asked you: " + "Do you have any food for me today? " * 3
             for n in range(30)]  # fmt: skip
    extras.add_provider(todo=lambda slug: asked)
    with agents.use("tilly"):
        built = await layers.build(
            where="", who=None, who_slugs=set(), tools="", recently=[], laws=[],
            extra_todo=extras.todo("tilly"), query="food", round_no=TEN)  # fmt: skip
    assert built.dropped["todo"] > 0
    assert "You are hungry" in built.todo and "The Kettle's shelf is low" in built.todo


async def test_the_anchor_counts_its_drinks(world):
    card = place_view.place("tavern")
    assert card["held"]["drink"] == 24 and card["stock"][0]["count"] == 24
    bodies.update("mira", place="tavern", credits=10)
    await _act(world, "mira", call("order_a_round"), round_no=12)
    assert get_item_manager().drinks() == 23


async def test_a_dry_bar_refuses_and_takes_no_money_until_a_shift_fills_it(world):
    get_item_manager().set_place_stock("tavern", {"drink": 0})
    bodies.update("mira", place="tavern", credits=10)
    found = await _act(world, "mira", call("order_a_round"), round_no=12)
    assert found[0]["refused"] and bodies.get("mira").credits == 10
    bodies.update("nell", place="tavern", energy=90)
    await _act(world, "nell", call("work"), round_no=8)  # 14:00: it is open
    assert get_item_manager().drinks() == 6


def test_the_overseer_sets_drinks_and_food_at_the_anchor_together(world):
    held = get_item_manager().set_place_stock("tavern", {"drink": 40, "stew": 2})
    assert held["drink"] == 40 and held["stew"] == 2


def test_a_save_from_before_the_count_opens_with_a_full_bar(world):
    assert world_state.get("tavern_drinks") is None and get_item_manager().drinks() == 24


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_the_anchors_card_shows_how_many_drinks_it_has_in_one_row(world):
    page = subprocess.run(
        ["node", str(ROOT / "tests" / "js" / "placecard.mjs"), str(ROOT / "app" / "web"),
         json.dumps(place_view.place("tavern"))],
        capture_output=True, text=True, encoding="utf-8", check=True).stdout  # fmt: skip
    assert 'data-count="drink" type="number" min="0" max="999" value="24"' in page
    assert page.count('data-price="drink"') == 1
