"""Plan 39, feature 9: a shop has a till and an owner. It can be bought, sold, inherited and lost,
and no euro appears or disappears on the way. A villager short of cash can ask a friend for a
loan."""

from __future__ import annotations

import pytest

from app.foundation.common_service import agents, village_time
from app.foundation.common_service.models.tools import Refused
from app.foundation.database_service.repositories import (
    bodies,
    commitments,
    events,
    relationships,
    town,
    world_state,
)
from app.foundation.sim_settings_service import get_sim_settings_manager
from app.sim.a2a_service.functions import loans
from app.sim.turn_service import get_turn_manager
from app.world.economy_service import get_economy_manager
from app.world.economy_service.functions import business_tools, businesses, tills
from tests.fakes import call

END = [call("end_turn", mood="fine", intention="carry on")]
SIX = village_time.round_at(1, 18)


def _shop(place: str = "tavern", **changes: object) -> dict:
    found = tills.load()
    found[place].update(changes)
    tills.save(found)
    return tills.load()[place]


def _total() -> int:
    return get_economy_manager().money_supply()["total"]


def test_takings_go_into_the_till_and_the_keeper_of_a_treasury_shop_gets_the_profit(world):
    economy, nell = get_economy_manager(), bodies.get("nell").credits
    bodies.update("moba", credits=100)
    before = _total()
    economy.sale("moba", "nell", 60, "A round for everyone")
    till = tills.load()["tavern"]["till"]
    assert bodies.get("nell").credits == nell and 50 <= till <= 60  # less the sales tax
    businesses.on_round(SIX)
    shop = tills.load()["tavern"]
    profit = till - 20  # what stays in the till for stock
    assert shop["till"] == 20 and shop["days"][-1]["profit"] == profit
    assert bodies.get("nell").credits == nell + profit  # no rent (the user's decision)
    assert _total() == before


def test_a_till_that_is_short_is_filled_from_the_keepers_pocket(world):
    economy = get_economy_manager()
    bodies.update("silas", credits=30)
    _shop("market", till=5)
    assert economy.payer("silas") == "till:market" and economy.means("till:market") == 35
    economy.pay(economy.payer("silas"), "mira", 12, "Flour")
    assert tills.load()["market"]["till"] == 0 and bodies.get("silas").credits == 23
    with pytest.raises(Refused):
        economy.pay(economy.payer("silas"), "mira", 24, "Too much flour")


async def test_a_villager_buys_a_treasury_shop_with_a_loan_and_then_takes_its_profit(world):
    bodies.update("hugo", credits=40)
    before, owed = _total(), get_economy_manager().treasury()
    world.script["hugo"] = [[call("buy_business", business="the Anchor")], END]
    await get_turn_manager().run_turn("hugo", "regular", 4)
    shop = tills.load()["tavern"]
    assert shop["owner"] == "hugo" and bodies.get("hugo").credits == 0
    assert get_economy_manager().treasury() == owed + 60 and _total() == before
    assert get_economy_manager().bank_loans("hugo")[0]["amount"] >= 20
    _shop(till=50)
    businesses.on_round(SIX)
    assert bodies.get("hugo").credits > 0  # the profit, less the keeper's wage


def test_an_owner_who_does_not_keep_the_shop_pays_the_keeper_and_gets_the_profit(
    world, monkeypatch
):
    _shop(owner="hugo", till=90)
    monkeypatch.setattr("app.world.economy_service.functions.workday.day_share", lambda *_a: 1.0)
    nell, hugo = bodies.get("nell").credits, bodies.get("hugo").credits
    businesses.on_round(SIX)
    wage = int(get_economy_manager().rules()["wage"])
    assert bodies.get("nell").credits == nell + wage
    assert bodies.get("hugo").credits == hugo + 90 - wage - 20


def test_a_shop_is_sold_for_the_owners_price_and_only_the_owner_can_offer_it(world):
    _shop(owner="nell")
    bodies.update("vince", credits=200)
    with pytest.raises(Refused):
        businesses.buy("vince", "tavern", 4)
    with pytest.raises(Refused):
        businesses.offer("vince", "tavern", 10, 4)
    businesses.offer("nell", "tavern", 120, 4)
    offers = business_tools.todo("vince")
    assert any("Nell Barrow sells" in line and "€120" in line for line in offers)
    nell = bodies.get("nell").credits
    businesses.buy("vince", "tavern", 5)
    assert tills.load()["tavern"]["owner"] == "vince" and bodies.get("nell").credits == nell + 120


def test_after_three_days_without_its_wages_paid_the_bank_sells_it_to_the_best_bid(world):
    _shop(owner="hugo", till=0)
    for day in range(1, 4):
        bodies.update("nell", credits=0)
        bodies.update("hugo", credits=0)
        events.append(village_time.round_at(day, 18), "wage_unpaid", actor="nell", place="tavern",
                      text="Nell could not pay a wage.")  # fmt: skip
        businesses.on_round(village_time.round_at(day, 18))
    sale = tills.load()["tavern"]["auction"]
    assert sale and events.latest(5, kind="business_failed")
    bodies.update("hugo", credits=90)
    bodies.update("bram", credits=70)
    businesses.bid("bram", "tavern", 60)
    with pytest.raises(Refused):
        businesses.bid("hugo", "tavern", 60)
    businesses.bid("hugo", "tavern", 80)
    bodies.update("hugo", credits=5)  # spent it: the next best bid wins
    businesses.on_round(sale["until"])
    assert tills.load()["tavern"]["owner"] == "bram" and bodies.get("bram").credits == 10
    assert bodies.get("hugo").credits == 5 + 60  # the old owner is paid


def test_a_dead_owners_shop_goes_to_whoever_they_were_closest_to(world):
    _shop(owner="nell")
    with agents.use("nell"):
        relationships.ensure("rosa")
        relationships.update("rosa", feeling=70)
    bodies.update("nell", status="dead", health=0)
    businesses.on_round(5)
    assert tills.load()["tavern"]["owner"] == "rosa"
    bodies.update("rosa", status="dead", health=0)
    businesses.on_round(6)
    assert tills.load()["tavern"]["owner"] == tills.PUBLIC


def test_state_jobs_and_older_worlds_have_no_tills(world):
    town.add_law(None, "state_jobs", "State jobs.", {}, 0)
    assert get_economy_manager().payer("nell") == "nell" and business_tools.todo("nell") == []
    town.end_law(town.laws_of("state_jobs")[0]["id"])
    get_sim_settings_manager().set_values({"BUSINESSES": False})
    nell = bodies.get("nell").credits
    bodies.update("moba", credits=50)
    get_economy_manager().sale("moba", "nell", 10, "A drink")
    assert bodies.get("nell").credits > nell and get_economy_manager().businesses() == []


async def test_a_villager_short_of_cash_asks_a_friend_who_then_lends(world):
    bodies.update("finch", credits=2, place="square")
    bodies.update("kodi", credits=90, place="square")
    assert any("Kodi" in line and "ask_for_loan" in line for line in loans.todo_lines("finch"))
    world.script["finch"] = [[call("ask_for_loan", villager="Kodi", amount=15, days=3)], END]
    await get_turn_manager().run_turn("finch", "regular", 4)
    assert any("Finch asks you to lend them €15" in line for line in loans.todo_lines("kodi"))
    world.script["kodi"] = [[call("lend", villager="Finch", amount=15, due_in_hours=72)], END]
    await get_turn_manager().run_turn("kodi", "regular", 5)
    rows = commitments.involving("loans", "finch", ("asked", "offered"))
    assert [r["status"] for r in rows] == ["offered"] and bodies.get("kodi").credits == 75


def test_a_wish_for_a_loan_that_nobody_answers_costs_nobody_anything(world):
    loan = commitments.add("loans", lender="kodi", borrower="finch", amount=15, due_round=28,
                           created_round=4)  # fmt: skip
    commitments.update("loans", loan, status="asked")
    had = bodies.get("kodi").credits
    loans.check_due(29)
    assert commitments.get("loans", loan)["status"] == "withdrawn"
    assert bodies.get("kodi").credits == had and world_state.get("businesses") is None
