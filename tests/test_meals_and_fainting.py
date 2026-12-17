"""Day 2 findings: eat inside a kitchen buys a meal, rain leaves the Market open, the tired are
sent to bed before they faint, and a faint burns food like sleep."""

from __future__ import annotations

import pytest

from app import defaults
from app.foundation.common_service import agents
from app.foundation.database_service.repositories import bodies, items, turns, world_state
from app.sim.turn_service import get_turn_manager
from app.world.map_service import get_map_manager
from app.world.needs_service.functions import bedtime, decay
from tests.fakes import call

END = [call("end_turn", mood="fine", intention="carry on")]
TEN = 4  # 10:00 on day one


@pytest.fixture(autouse=True)
def _clear_skies(world):
    get_map_manager().set_weather("clear", 0, 48)


async def _act(world, slug: str, *parts) -> list[dict]:
    world.script[slug] = [[p] for p in parts] + [END]
    outcome = await get_turn_manager().run_turn(slug, "regular", TEN)
    with agents.use(slug):
        return turns.calls_of(outcome.turn_id)


def _empty_handed(slug: str, place: str, credits: int) -> None:
    for held_in in ("hand", "home", "shop"):
        for item in items.held(slug, held_in):
            items.move(item["id"], None, "gone")
    bodies.update(slug, place=place, credits=credits, fullness=10)


async def test_eat_with_empty_hands_inside_the_kettle_buys_a_hot_meal(world):
    _empty_handed("kodi", "cafe", 20)
    items.add("stew", "tilly", held_in="shop")
    calls = await _act(world, "kodi", call("eat"))
    assert "you buy a hot meal here" in calls[0]["result"] and not calls[0]["refused"]
    kodi = bodies.get("kodi")
    assert kodi.fullness == 50 and kodi.credits < 20
    assert not items.count("tilly", "stew", "shop")


async def test_eat_at_the_kettle_without_money_is_refused_and_keeps_the_stock(world):
    _empty_handed("kodi", "cafe", 0)
    items.add("stew", "tilly", held_in="shop")
    calls = await _act(world, "kodi", call("eat"))
    assert calls[0]["refused"] and "you have €0" in calls[0]["result"]
    assert items.count("tilly", "stew", "shop") == 1


async def test_eat_with_empty_hands_away_from_a_kitchen_still_says_where_food_is(world):
    _empty_handed("kodi", "workshop", 20)
    calls = await _act(world, "kodi", call("eat"))
    assert calls[0]["refused"] and calls[0]["result"].startswith("You have no food.")


def test_rain_leaves_the_market_open_and_a_storm_shuts_it():
    maps = get_map_manager()
    assert maps.closed_reason("market", TEN, "rain") is None
    assert "storm" in maps.closed_reason("market", TEN, "storm")


def test_a_worn_out_villager_is_sent_home_to_sleep_before_bedtime(world):
    world_state.set_value("round", 10)  # 16:00
    bodies.update("rex", status="awake", energy=defaults.LOW_ENERGY - 1)
    assert bedtime.todo("rex", 10)[0].startswith("Worn out")
    bodies.update("rex", energy=defaults.LOW_ENERGY + 10)
    assert bedtime.todo("rex", 10) == []
    assert bedtime.todo("rex", 17) == [bedtime.BEDTIME_LINE]  # 23:00


def test_walks_cost_at_most_two_energy():
    maps = get_map_manager()
    costs = {maps.walk_energy(a, b) for a in ("home_1", "farm", "port") for b in ("cafe", "park")}
    assert costs and max(costs) <= 2 and min(costs) >= 1


def test_a_fainted_villager_gets_hungry_as_slowly_as_a_sleeper(world):
    bodies.update("rex", status="unconscious", energy=0)
    assert decay.hour_deltas(bodies.get("rex"), 18)["fullness"] == -defaults.HUNGER["asleep"]
    bodies.update("rex", status="awake", energy=50)
    assert decay.hour_deltas(bodies.get("rex"), 6)["fullness"] == -defaults.HUNGER["awake"]
