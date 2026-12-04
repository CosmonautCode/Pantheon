"""After plan 14: cooking at home, the pantry, building cards and Vince the criminal."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.config import get_settings
from app.foundation.common_service import agents
from app.foundation.database_service.repositories import (
    bodies,
    items,
    relationships,
    town,
    world_state,
)
from app.main import create_app
from app.sim.turn_service import get_turn_manager
from app.sim.turn_service.functions import extras
from app.world.item_service import get_item_manager
from app.world.map_service import get_map_manager
from app.world.village_service import get_village_manager
from tests.fakes import call

END = [call("end_turn", mood="fine", intention="carry on")]


async def _turn(world, slug: str, *steps, round_no: int = 4) -> None:
    world.script[slug] = [*[[s] for s in steps], END]
    await get_turn_manager().run_turn(slug, "regular", round_no)


async def test_villagers_cook_at_home_from_ingredients_and_eat_from_the_pantry(world):
    home = bodies.get("jonas").home_place
    bodies.update("jonas", place=home, fullness=20)
    items.add("vegetables", "jonas")
    items.add("vegetables", "jonas", held_in="home")
    await _turn(world, "jonas", call("cook", dish="soup"))
    assert get_item_manager().pantry("jonas").get("soup") == 1
    await _turn(world, "jonas", call("eat", item="soup"), round_no=21)  # 03:00, shops shut
    assert bodies.get("jonas").fullness >= 46


def test_an_empty_pantry_in_the_evening_asks_for_shopping(world):
    for item in items.held("mira") + items.held("mira", "home"):
        items.move(item["id"], None, "gone")
    world_state.set_value("round", 4)  # 10:00
    assert not any("pantry is nearly empty" in line for line in extras.todo("mira"))
    world_state.set_value("round", 11)  # 17:00
    assert any("pantry is nearly empty" in line for line in extras.todo("mira"))


def test_clicking_a_building_shows_what_it_holds(settings, fake, monkeypatch):
    monkeypatch.setattr("app.main.get_settings", lambda: settings)
    with TestClient(create_app()) as client:
        market = client.get("/api/places/market").json()
        assert any(s["item"] == "flour" for s in market["stock"])
        home = client.get("/api/places/home_1").json()
        assert home["residents"] and "stored" in home
        assert client.get("/api/places/nowhere").status_code == 404
    get_settings.cache_clear()


def test_vince_is_written_as_a_criminal_willing_to_kill(world):
    assert "willing to kill" in agents.profile("vince").persona


async def test_construction_material_repairs_a_house_and_a_building(world):
    village = get_village_manager()
    home = bodies.get("ines").home_place
    village.set_condition(home, 40)
    bodies.update("ines", place=home)
    items.add("construction_material", "ines")
    await _turn(world, "ines", call("repair_place"))
    assert village.condition(home) >= 70  # 30, plus Crafting skill
    assert get_village_manager().market_stock().get("construction_material", 0) > 0


def test_buildings_start_between_85_and_100_and_not_all_alike(world):
    village = get_village_manager()
    found = [village.condition(k) for k in ("market", "cafe", "library", "bank", "tavern", "farm")]
    assert all(85 <= v <= 100 for v in found) and len(set(found)) > 1


def test_businesses_close_at_22_and_the_market_opens_at_7(world):
    maps = get_map_manager()
    assert maps.hours_of("market") == (7, 22) and maps.hours_of("tavern") == (12, 22)
    assert maps.hours_of("watch_house") is None


async def test_an_emergency_keeps_the_town_hall_open_all_night(world):
    town.set_office("mayor", "cyrus", 0)
    await _turn(world, "cyrus", call("declare_emergency", reason="the storm"))
    assert get_map_manager().hours_of("town_hall") is None
    await _turn(world, "cyrus", call("end_emergency"), round_no=5)
    assert get_map_manager().hours_of("town_hall") == (8, 22)


def test_the_building_popup_sets_stock_and_prices(settings, fake, monkeypatch):
    monkeypatch.setattr("app.main.get_settings", lambda: settings)
    with TestClient(create_app()) as client:
        ok = client.post("/api/economy/place/market", json={"stock": {"fish": 7},
                         "prices": {"fish": 9}})  # fmt: skip
        assert ok.is_success and ok.json()["stock"]["fish"] == 7
        assert client.get("/api/places/market").json()["held"]["fish"] == 7
        cafe = client.post("/api/economy/place/cafe", json={"stock": {"bread": 3},
                           "prices": {"meal": 5}})  # fmt: skip
        assert cafe.json()["stock"].get("bread") == 3
        home = client.post("/api/economy/place/home_2", json={"stock": {"soup": 2}})
        assert home.json()["stock"].get("soup") == 2
        assert (
            client.post("/api/economy/place/market", json={"stock": {"gold": 1}}).status_code == 422
        )
    get_settings.cache_clear()


def test_finch_and_kodi_arrive_engaged_and_close_to_waffles(world):
    with agents.use("finch"):
        assert relationships.get("kodi")["romance"] >= 80
    with agents.use("waffles"):
        assert relationships.get("kodi")["trust"] >= 70
    assert "moss" not in agents.profile("finch").persona.lower()
