"""Plan 15: a closed economy. Money only moves between accounts; the boat is the only door."""

from __future__ import annotations

from app.fleet.runtime_service.functions import wiring
from app.foundation.database_service.repositories import bodies, items, world_state
from app.sim.turn_service import get_turn_manager
from app.world.economy_service import get_economy_manager
from app.world.economy_service.functions import workday
from app.world.item_service import get_item_manager
from app.world.village_service import get_village_manager
from tests.fakes import call

END = [call("end_turn", mood="fine", intention="carry on")]


async def _turn(world, slug: str, *steps, round_no: int = 4) -> None:
    world.script[slug] = [*[[s] for s in steps], END]
    await get_turn_manager().run_turn(slug, "regular", round_no)


async def test_a_shift_makes_goods_not_money_and_selling_them_pays(world):
    economy = get_economy_manager()
    bodies.update("jonas", place="farm", credits=0, energy=80)
    before = economy.money_supply()["total"]
    await _turn(world, "jonas", call("work"))
    assert bodies.get("jonas").credits == 0 and items.held("jonas")
    assert economy.money_supply()["total"] == before  # nothing was created


async def test_hired_and_public_workers_are_paid_at_six_for_the_share_of_the_day(world):
    economy = get_economy_manager()
    bodies.update("kodi", place="workshop", credits=30)
    bodies.update("odette", place="workshop", credits=0, energy=80)
    await _turn(world, "odette", call("work"))
    assert not economy.shifts_today("odette", 4)  # not hired: refused
    await _turn(world, "kodi", call("hire", villager="Odette", daily_wage=8, days=2))
    for r in (3, 4, 5, 7):  # four shifts (09:00 to 13:00, not the lunch hour): half a day
        await _turn(world, "odette", call("work"), round_no=r)
    assert bodies.get("odette").credits == 0  # nothing until payday
    bodies.update("rex", place="watch_house", credits=0, energy=80)
    for r in (9, 10):  # two shifts: a quarter of the salary
        await _turn(world, "rex", call("work"), round_no=r)
    await wiring._economy_round(12)  # 18:00, payday
    assert bodies.get("odette").credits == 4 and bodies.get("kodi").credits == 26
    assert bodies.get("rex").credits == round(15 * 2 / 8)


async def test_a_listing_at_the_market_pays_its_seller(world):
    economy = get_economy_manager()
    bodies.update("rosa", place="market", credits=10)
    bodies.update("tilly", place="market", credits=20)
    items.add("fish", "rosa")
    await _turn(world, "rosa", call("list_for_sale", item="fish", price=2))
    world_state.set_value("market_stock", '{"bread": 3}')
    before = economy.money_supply()["total"]
    await _turn(world, "tilly", call("buy_item", item="fish"))
    assert bodies.get("rosa").credits == 10 - 1 + 2  # stall fee to Silas, then the sale
    assert economy.money_supply()["total"] == before


async def test_the_boat_is_the_only_door_and_customs_go_to_the_treasury(world):
    economy, village = get_economy_manager(), get_village_manager()
    get_village_manager().set_boat_manifest({"tea": 2})
    await village.on_round(24)  # day 2, 06:00: the boat docks
    world_state.set_value("treasury", 100)
    bodies.update("rosa", place="port", credits=0)
    items.add("fish", "rosa")
    before = economy.money_supply()["total"]
    await _turn(world, "rosa", call("sell_to_boat", item="fish"), round_no=25)
    gained = economy.money_supply()["total"] - before
    assert gained > 0 and economy.trade_flows(25)["exports"] == gained
    assert economy.treasury() >= 100  # export duty


async def test_a_meal_uses_the_cafe_shelf_and_pays_the_cook(world):
    economy = get_economy_manager()
    bodies.update("tilly", place="cafe", credits=0)
    bodies.update("rex", place="cafe", credits=10, fullness=20)
    items.add("bread", "tilly", held_in="shop")
    before = economy.money_supply()["total"]
    await _turn(world, "rex", call("buy_meal"))
    assert economy.means(economy.payer("tilly")) > 0  # the Kettle's till and the cook's pocket
    assert bodies.get("rex").fullness >= 60
    assert economy.money_supply()["total"] == before
    bodies.update("rex", credits=10)
    await _turn(world, "rex", call("buy_meal"), round_no=5)
    assert bodies.get("rex").credits == 10  # the shelf is empty now: refused


async def test_overtime_outside_eight_to_five_pays_a_quarter_more(world):
    assert workday.overtime(19) and not workday.overtime(9)
    bodies.update("rex", place="watch_house", credits=0, energy=90)
    for r in (13, 14):  # 19:00 and 20:00: overtime, paid at the next payday
        await _turn(world, "rex", call("work"), round_no=r)
    assert get_economy_manager().day_share("rex", 36) == 2 * 1.25 / 8


async def test_the_kettle_opens_with_a_day_of_food_and_serves_stew(world):
    await get_item_manager().on_round(1)
    bodies.update("tilly", place="cafe")
    bodies.update("bram", place="cafe", credits=10, fullness=20)
    await _turn(world, "bram", call("buy_meal"))
    assert get_item_manager().place_stock("cafe")["stew"] == 5  # 6 at the start (doc 34)
