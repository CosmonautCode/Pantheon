"""After plan 14: cooking at home, the pantry, building cards and Vince the criminal."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.config import get_settings
from app.foundation.common_service import agents
from app.foundation.database_service.repositories import bodies, items, world_state
from app.main import create_app
from app.sim.turn_service import get_turn_manager
from app.sim.turn_service.functions import extras
from app.world.item_service import get_item_manager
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
