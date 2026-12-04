"""Phase 3: needs restore, wages, prices, inventory limits, crafting, care and trust."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.config import get_settings
from app.foundation.common_service import agents
from app.foundation.database_service.repositories import bodies, items, relationships
from app.main import create_app
from app.sim.turn_service import get_turn_manager
from app.world.item_service import get_item_manager
from app.world.map_service import get_map_manager
from app.world.village_service import get_village_manager
from tests.fakes import call

END = [call("end_turn", mood="fine", intention="carry on")]


async def test_eating_restores_fullness_and_food_is_used_up(world):
    bodies.update("mira", fullness=20)
    world.script["mira"] = [[call("eat", item="bread")], END]
    await get_turn_manager().run_turn("mira", "regular", 0)
    assert bodies.get("mira").fullness == 38
    assert get_item_manager().carried("mira") == {"apple": 1}


async def test_a_shift_pays_double_at_your_own_workplace_and_makes_goods(world):
    bodies.update("jonas", place="farm")
    bodies.update("odette", place="farm")
    world.script["jonas"] = [[call("work")], END]
    world.script["odette"] = [[call("work")], END]
    await get_turn_manager().run_turn("jonas", "regular", 2)
    await get_turn_manager().run_turn("odette", "regular", 2)
    assert bodies.get("jonas").credits == 30 and bodies.get("odette").credits == 25  # £5 wage
    assert get_item_manager().carried("jonas")["apple"] == 2


async def test_buying_needs_credits_and_trading_skill_lowers_prices(world):
    bodies.update("silas", place="market", credits=2)
    bodies.update("pia", place="market", credits=2)
    world.script["silas"] = [[call("buy_item", item="fish")], END]
    world.script["pia"] = [[call("buy_item", item="fish")], END]
    await get_turn_manager().run_turn("silas", "regular", 2)
    await get_turn_manager().run_turn("pia", "regular", 2)
    assert get_item_manager().carried("silas").get("fish") == 1  # Trading 2: 2 credits
    assert "fish" not in get_item_manager().carried("pia")


async def test_hands_hold_ten_items_and_crafting_uses_parts(world):
    bodies.update("ines", place="workshop")
    for _ in range(4):
        items.add("parts", "ines")
    for _ in range(4):
        items.add("apple", "ines")
    world.script["ines"] = [[call("craft", recipe="chair")], [call("work")], END]
    await get_turn_manager().run_turn("ines", "regular", 2)
    carried = get_item_manager().carried("ines")
    assert carried["chair"] == 1 and carried["parts"] == 2
    assert sum(carried.values()) <= 10


async def test_treating_a_patient_heals_them_and_raises_their_trust(world):
    bodies.update("mira", place="clinic")
    bodies.update("rex", place="clinic", health=40)
    world.script["mira"] = [[call("treat_agent", villager="Rex")], END]
    await get_turn_manager().run_turn("mira", "regular", 2)
    assert bodies.get("rex").health == 60
    with agents.use("rex"):
        row = relationships.get("mira")
    assert row["trust"] == 55 and row["feeling"] == 6


async def test_the_market_sells_only_its_stock_and_the_boat_restocks_it(world):
    village = get_village_manager()
    village.set_market_stock({"fish": 1})
    village.set_boat_manifest({"fish": 5, "bread": 2})
    bodies.update("silas", place="market", credits=20)
    world.script["silas"] = [[call("buy_item", item="fish")], [call("buy_item", item="fish")], END]
    await get_turn_manager().run_turn("silas", "regular", 2)
    assert get_item_manager().carried("silas").get("fish") == 1
    assert village.market_stock()["fish"] == 0
    get_map_manager().set_weather("clear", 0, 48)
    await village.on_round(24)  # day 2, 06:00: the boat docks and unloads
    assert village.boat_docked()
    assert village.market_stock()["fish"] == 5 and village.market_stock()["bread"] == 2


def test_the_economy_page_sets_stock_cargo_and_prices(settings, fake, monkeypatch):
    monkeypatch.setattr("app.main.get_settings", lambda: settings)
    with TestClient(create_app()) as client:
        ok = client.post("/api/economy/market", json={"stock": {"bread": 3},
                         "manifest": {"apple": 9}, "prices": {"bread": 4}})  # fmt: skip
        assert ok.is_success
        eco = client.get("/api/economy").json()
        assert eco["market_stock"] == {"bread": 3} and eco["boat_manifest"] == {"apple": 9}
        assert eco["price_factors"]["bread"] == 2.0
        assert client.post("/api/economy/market", json={"stock": {"gold": 1}}).status_code == 422
    get_settings.cache_clear()


def test_buildings_can_be_repaired_reopened_and_given_new_hours(settings, fake, monkeypatch):
    monkeypatch.setattr("app.main.get_settings", lambda: settings)
    with TestClient(create_app()) as client:
        r = client.post("/api/economy/building", json={"place": "market", "condition": 20,
                        "open_from": 6, "open_until": 23, "closed_hours": 3})  # fmt: skip
        assert r.is_success and r.json()["hours"] == [6, 23]
        b = {x["key"]: x for x in client.get("/api/economy").json()["buildings"]}
        assert b["market"]["condition"] == 20 and b["market"]["closed"]
        assert client.post("/api/economy/building", json={"place": "market",
                           "closed_hours": 0, "always_open": True}).is_success  # fmt: skip
        b = {x["key"]: x for x in client.get("/api/economy").json()["buildings"]}
        assert b["market"]["hours"] is None and not b["market"]["closed"]
        assert client.post("/api/economy/building", json={"place": "home_1"}).status_code == 404
    get_settings.cache_clear()


async def test_the_watchman_carries_a_pistol_that_kills_and_it_can_be_deleted(world):
    assert get_item_manager().carried("rex").get("m-9_pistol") == 1
    bodies.update("mira", place=bodies.get("rex").place)
    world.script["rex"] = [[call("use_on", villager="Mira", item="M-9 pistol")], END]
    await get_turn_manager().run_turn("rex", "regular", 2)
    assert bodies.get("mira").status == "faded"
    assert get_item_manager().carried("rex").get("m-9_pistol") == 1  # not used up
    assert get_item_manager().delete_custom("m-9_pistol")
    assert not get_item_manager().carried("rex").get("m-9_pistol")
    assert not get_item_manager().delete_custom("bread")


async def test_the_bank_keeps_savings_and_the_tavern_sells_drinks(world):
    bodies.update("hugo", place="bank", credits=20)
    world.script["hugo"] = [[call("deposit", amount=15)], [call("withdraw", amount=5)], END]
    await get_turn_manager().run_turn("hugo", "regular", 4)
    assert bodies.get("hugo").credits == 10
    bodies.update("nell", place="tavern", credits=5, mood=50)
    world.script["nell"] = [[call("order_a_round")], END]
    await get_turn_manager().run_turn("nell", "regular", 14)
    assert bodies.get("nell").credits == 2 and bodies.get("nell").mood > 50
