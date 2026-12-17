"""Doc 34 step 4b: the food and money changes the economy model chose."""

from __future__ import annotations

import json

from app import defaults
from app.fleet.runtime_service.functions import numbers
from app.foundation.common_service import agents
from app.foundation.database_service.repositories import (
    bodies,
    events,
    items,
    offers,
    turns,
    world_state,
)
from app.foundation.sim_settings_service import get_sim_settings_manager
from app.sim.turn_service import get_turn_manager
from app.sim.turn_service.functions import scheduler
from app.world.economy_service import get_economy_manager
from app.world.economy_service.functions import public_works
from app.world.item_service.functions import menu_price, restock
from app.world.needs_service.functions import decay
from app.world.village_service import get_village_manager
from app.world.village_service.functions import market
from app.world.work_service import get_work_manager
from tests.fakes import call

END = [call("end_turn", mood="fine", intention="carry on")]
NINE = 3  # round 3 is 09:00 on day one


async def _act(world, slug: str, *parts, round_no: int = NINE) -> list[dict]:
    world.script[slug] = [list(parts), END]
    outcome = await get_turn_manager().run_turn(slug, "regular", round_no)
    with agents.use(slug):
        return turns.calls_of(outcome.turn_id)


def test_the_boat_brings_food_by_default_in_a_new_world(world):
    assert {"flour", "vegetables", "fish", "apple"} <= set(defaults.MANIFEST)


def test_existing_saves_keep_their_economy_numbers(world):
    world_state.set_value("numbers", "")
    assert "MANIFEST" in numbers.pin(populated=True)
    assert defaults.MANIFEST["flour"] == 0
    assert defaults.HUNGER["asleep"] == 4 and defaults.ECON_RULES["wage"] == 5
    assert numbers.pin(populated=True) == []  # once only
    get_sim_settings_manager().reset()


def test_hunger_falls_more_slowly_while_asleep(world):
    bodies.update("mira", status="asleep")
    assert decay.hour_deltas(bodies.get("mira"), 20)["fullness"] == -2


def test_a_tax_on_small_sales_adds_up(world):
    world_state.set_value("nations", json.dumps({"halden": {"tax_rate": 10}}))
    bodies.update("mira", credits=20)
    before = get_economy_manager().treasury()
    for _ in range(10):
        get_economy_manager().sale("mira", "tilly", 1, "A drink")
    assert get_economy_manager().treasury() == before + 1  # 10% of €10, not 0


def test_the_market_trader_restocks_to_his_targets_with_his_own_money_when_the_boat_docks(world):
    market.set_stock({"fish": 1})
    world_state.set_value("boat_until", 100)
    market.unload()
    bodies.update("silas", credits=60)
    bought = restock.standing_order(NINE)
    assert bought.get("fish", 0) >= 1
    assert market.stock()["fish"] > 1 and bodies.get("silas").credits < 60
    assert restock.standing_order(NINE) == {}  # once a day


def test_the_meal_price_follows_ingredient_cost(world):
    for item in items.held("tilly", "shop"):
        items.move(item["id"], None, "gone")
    for _ in range(4):
        items.add("fish", "tilly", held_in="shop")  # €3 each
    assert menu_price.update() == 5  # €3 of fish + €1.50, rounded


def test_the_clerk_posts_public_works_when_the_treasury_is_above_its_reserve(world):
    bodies.update("cyrus", credits=0)
    chosen = public_works.assign(24, get_work_manager().workplaces())
    assert "cyrus" in chosen  # €1,000 in the Treasury, €600 reserve
    get_economy_manager().treasury_add(-get_economy_manager().treasury() + 500)
    assert public_works.assign(48, get_work_manager().workplaces()) == []


async def test_eat_with_no_item_eats_the_best_food_you_carry(world):
    items.add("fish", "mira")
    bodies.update("mira", fullness=20)
    found = await _act(world, "mira", call("eat", item=""))
    assert "fish" in found[0]["result"]
    found = await _act(world, "mira", call("eat", item="stew"))
    assert "You have no stew" in found[0]["result"]


async def test_a_work_block_plays_shifts_without_model_turns(world):
    bodies.update("jonas", place="farm", fullness=90, energy=80)
    found = await _act(world, "jonas", call("start_shift", hours=3), round_no=2)  # 08:00
    assert found[0]["refused"] == 0
    work = get_work_manager()
    await work.on_round(3)
    assert work.working(3) == {"jonas"}
    assert "jonas" not in scheduler.order(3, bodies.all_bodies())
    await work.on_round(4)
    assert work.work_block("jonas") is None  # three hours: now, 09:00, 10:00


async def test_being_spoken_to_ends_a_work_block_with_a_turn(world):
    bodies.update("jonas", place="farm", fullness=90, energy=80)
    bodies.update("rosa", place="farm")
    await _act(world, "jonas", call("start_shift", hours=4), round_no=2)
    await _act(world, "rosa", call("say_to", villager="Jonas", text="Jonas, a word?"), round_no=2)
    work = get_work_manager()
    await work.on_round(3)
    assert work.working(3) == set() and work.work_block("jonas") is None
    assert "someone wants you" in events.latest(3, kind="shift_ended")[-1]["text"]


async def test_a_buy_order_holds_the_money_and_pays_the_seller(world):
    bodies.update("tilly", place="cafe", credits=30)
    await _act(world, "tilly", call("post_buy_order", item="vegetables", price=1, count=3))
    assert bodies.get("tilly").credits == 27
    order = json.loads(world_state.get("buy_orders"))[0]
    bodies.update("jonas", place="cafe", credits=0)
    for _ in range(2):
        items.add("vegetables", "jonas")
    found = await _act(world, "jonas", call("sell_to_order", order_id=order["id"], count=3))
    assert "sold 2 vegetables for €2" in found[0]["result"]
    assert bodies.get("jonas").credits == 2
    assert items.count("tilly", "vegetables", "shop") >= 2


async def test_a_shop_owner_can_offer_goods_from_the_shelf(world):
    bodies.update("tilly", place="cafe")
    bodies.update("mira", place="cafe")
    for item in items.held("tilly"):
        items.move(item["id"], None, "gone")
    items.add("bread", "tilly", held_in="shop")
    found = await _act(world, "tilly", call("offer", villager="Mira", give="1 bread", want="€2"))
    assert found[0]["refused"] == 0 and offers.open_for("mira")


async def test_asking_for_a_meal_points_to_the_kettle(world):
    bodies.update("mira", place="cafe")
    bodies.update("tilly", place="cafe")
    found = await _act(world, "mira", call("request", villager="Tilly", want="a meal",
                                           reason="hungry"))  # fmt: skip
    assert found[0]["refused"] == 1 and "buy_meal" in found[0]["result"]


async def test_the_snapshot_shows_the_hours_left_at_work(world):
    bodies.update("jonas", place="farm", fullness=90, energy=80)
    await _act(world, "jonas", call("start_shift", hours=3), round_no=2)
    assert get_village_manager().snapshot(include_map=False)["working"] == {"jonas": 3}
