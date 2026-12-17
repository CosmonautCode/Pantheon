"""Phase 1: the map, walking, hearing, weather, opening hours and the needs clock."""

from __future__ import annotations

import itertools

from app.foundation.database_service.repositories import bodies, events
from app.world.map_service import get_map_manager
from app.world.needs_service import get_needs_manager


def test_every_place_is_reachable_from_every_other():
    maps = get_map_manager()
    keys = [p.key for p in maps.places()]
    assert len(keys) == 36 and len({p.kind for p in maps.places()}) == 18
    for a, b in itertools.combinations(keys, 2):
        assert maps.distance(a, b) > 0


def test_walking_takes_longer_across_the_village_and_twice_as_long_in_a_storm():
    maps = get_map_manager()
    near, far = maps.walk_minutes("square", "town_hall"), maps.walk_minutes("farm", "terminal")
    assert 5 < near < far <= 60
    assert maps.walk_minutes("farm", "terminal", storm=True) == far * 2


def test_speech_indoors_stays_inside_and_a_shout_carries():
    maps = get_map_manager()
    assert maps.hearing_places("cafe") == {"cafe"}
    assert "town_hall" in maps.shout_places("square")


def test_weather_is_repeatable_from_the_seed():
    maps = get_map_manager()
    first = [maps.weather(7, r) for r in range(48)]
    assert first == [maps.weather(7, r) for r in range(48)]
    assert first != [maps.weather(8, r) for r in range(48)]


def test_the_market_closes_at_night_and_in_a_storm_but_not_in_rain():
    maps = get_map_manager()
    assert maps.closed_reason("market", 4, "clear") is None  # 10:00
    assert maps.closed_reason("market", 16, "clear")  # 22:00
    assert maps.closed_reason("market", 4, "rain") is None
    assert maps.closed_reason("market", 4, "storm")
    assert maps.resolve("the kettle") == "cafe" and maps.resolve("home", own_home=3) == "home_3"


def test_cafe_closes_at_20_by_default():
    maps = get_map_manager()
    assert maps.hours_of("cafe") == (6, 20)
    assert maps.closed_reason("cafe", 13, "clear") is None
    assert maps.closed_reason("cafe", 14, "clear")


def test_needs_decay_each_hour_and_starving_to_zero_health_is_death(world):
    bodies.update("mira", fullness=0, health=4)
    get_needs_manager().tick_all(2)
    mira = bodies.get("mira")
    assert mira.is_dead and mira.health == 0
    assert any(e["kind"] == "died" for e in events.latest(20))
    jonas = bodies.get("jonas")
    assert jonas.fullness == 62 and jonas.energy == 74


def test_a_villager_who_dies_is_skipped_by_every_later_hour(world):
    bodies.update("rex", health=0, needs_round=3)
    get_needs_manager().tick_all(4)
    get_needs_manager().tick_all(9)
    rex = bodies.get("rex")
    assert rex.is_dead and rex.health == 0 and rex.needs_round == 4  # no hour after death
