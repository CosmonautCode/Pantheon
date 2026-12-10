"""Stage 3: romance, the trader's new items, building conditions, weather, the nation, the
Overseer walking, and maps with save, load and new simulations."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.config import get_settings
from app.foundation.common_service import agents
from app.foundation.database_service.repositories import (
    bodies,
    events,
    items,
    relationships,
    town,
    world_state,
)
from app.main import create_app
from app.mind.relationship_service import get_relationship_manager
from app.sim.narrator_service import get_narrator_manager
from app.sim.turn_service import get_turn_manager
from app.world.governance_service import get_governance_manager
from app.world.map_service import get_map_manager
from app.world.village_service import get_village_manager
from tests.fakes import call

END = [call("end_turn", mood="fine", intention="carry on")]


async def _turn(world, slug: str, *steps, round_no: int = 4, kind: str = "regular"):
    world.script[slug] = [*[[s] for s in steps], END]
    return await get_turn_manager().run_turn(slug, kind, round_no)


def test_romance_grows_only_with_warm_feeling(world):
    rel = get_relationship_manager()
    rel.apply_deed("odette", "bram", "flowers", round_no=1, reason="flowers")
    with agents.use("odette"):
        assert relationships.get("bram")["romance"] == 0
        relationships.update("bram", feeling=50)
    rel.apply_deed("odette", "bram", "flowers", round_no=2, reason="flowers")
    with agents.use("odette"):
        assert relationships.get("bram")["romance"] == 7


async def test_a_new_item_is_sold_by_the_trader_and_a_weapon_is_judged(world):
    get_narrator_manager().god("create_item", name="Cudgel", price=4, about="a heavy club",
                               effects={}, target_effects={"health": -20}, consumed=False,
                               boat=True, message="")  # fmt: skip
    bodies.update("silas", place="port")
    world_state.set_value("boat_until", 99)
    await _turn(world, "silas", call("buy_from_boat", item="cudgel"), round_no=2)
    assert items.count("silas", "cudgel") == 1
    bodies.update("bram", place="port")
    await _turn(world, "silas", call("use_on", villager="Bram", item="cudgel"), round_no=3)
    assert bodies.get("bram").health == 80
    assert any(e["kind"] == "attacked" for e in events.latest(10))


async def test_conditions_are_real_and_can_be_repaired(world):
    village = get_village_manager()
    village.set_condition("port", 0)
    assert "port" in village.closed_now()
    village.set_condition("port", 40)
    bodies.update("kodi", place="port")
    items.add("parts", "kodi")
    await _turn(world, "kodi", call("repair_place"), round_no=3)
    assert village.condition("port") == 70  # 20 + 5 for each Crafting level (2)


def test_weather_forecast_and_override(world):
    maps = get_map_manager()
    assert len(maps.forecast(7, 0)) == 3
    get_narrator_manager().god("set_weather", key="storm", hours=4, message="")
    assert maps.weather(7, get_village_manager().current_round()) == "storm"


async def test_the_governor_changes_small_things_alone(world):
    town.set_office("mayor", "cyrus", 0)
    await _turn(world, "cyrus", call("set_tax", percent=5, reason="roads"),
                call("set_tax", percent=30, reason="greed"))  # fmt: skip
    assert get_governance_manager().nation()["tax_rate"] == 5
    assert get_governance_manager().nation()["leader"] == "cyrus"


async def test_the_overseer_walks_speaks_and_blesses(world):
    narrator = get_narrator_manager()
    narrator.avatar("move", place="cafe")
    bodies.update("tilly", place="cafe", mood=40)
    narrator.avatar("say", text="Keep the kettle warm.", villager="Tilly")
    narrator.avatar("act", kind="bless", villager="Tilly")
    assert bodies.get("tilly").mood == 55
    await _turn(world, "tilly", call("say_to", villager="Overseer", text="Who are you?"),
                kind="reaction")  # fmt: skip
    assert narrator.inbox()[0]["data"]["line"] == "Who are you?"


def test_maps_save_load_and_new_simulation(settings, fake, monkeypatch):
    monkeypatch.setattr("app.main.get_settings", lambda: settings)
    with TestClient(create_app()) as client:
        assert {m["key"] for m in client.get("/api/overseer/sims").json()["maps"]} == {
            "lemnos", "mancia"}  # fmt: skip
        assert client.post("/api/overseer/sims/save", json={"name": "first"}).is_success
        bodies.update("mira", credits=99)
        assert client.post("/api/overseer/sims/load", json={"name": "first"}).is_success
        assert bodies.get("mira").credits == 20
        assert client.post("/api/overseer/sims/new", json={"map": "lemnos", "seed": 3}).is_success
        world = client.get("/api/world").json()
        assert len(world["map"]["grid"]) == 124 and world["map"]["key"] == "lemnos"
        saves = client.get("/api/overseer/sims").json()["saves"]
        assert any(s["name"].startswith("autosave") for s in saves)
    get_map_manager().select_map("halden")
    get_settings.cache_clear()
