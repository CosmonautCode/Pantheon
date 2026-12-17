"""Doc 35 section 3: fire grows each round, spreads, burns buildings down, and is put out with
buckets of water; arson is a crime; random fires are rare and off for older saves."""

from __future__ import annotations

from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import TurnRun
from app.foundation.database_service.repositories import bodies, events, items, turns
from app.foundation.sim_settings_service import get_sim_settings_manager
from app.sim.turn_service import get_turn_manager
from app.world.disaster_service.functions import fire, fire_roll, notice
from app.world.justice_service.functions import enforcement
from app.world.village_service import get_village_manager
from tests.fakes import call

END = [call("end_turn", mood="fine", intention="carry on")]
SEED = 7


async def _act(world, slug: str, *parts, round_no: int = 3) -> list[dict]:
    world.script[slug] = [list(parts), END]
    outcome = await get_turn_manager().run_turn(slug, "regular", round_no)
    with agents.use(slug):
        return turns.calls_of(outcome.turn_id)


def _run(slug: str, place: str) -> TurnRun:
    return TurnRun(slug=slug, round=3, turn_id=0, kind="regular", calls_left=5,
                   minutes_left=60, place=place)  # fmt: skip


def test_a_fire_grows_each_round_and_faster_in_a_storm(world):
    fire.start("library", 20, 3, "test")
    fire.on_round(4, "clear", SEED)
    assert fire.level("library") == 28
    fire.on_round(5, "rain", SEED)
    assert fire.level("library") == 32
    fire.on_round(6, "storm", SEED)
    assert fire.level("library") == 46


def test_a_fire_burns_the_condition_with_no_wear_floor(world):
    village = get_village_manager()
    village.set_condition("library", 90)
    fire.start("library", 42, 3, "test")
    fire.on_round(4, "clear", SEED)
    assert village.condition("library") == 90 - 50 // 5


def test_a_building_that_burns_to_nothing_is_destroyed_and_the_fire_stops(world):
    village = get_village_manager()
    village.set_condition("library", 5)
    fire.start("library", 50, 3, "test")
    assert fire.on_round(4, "clear", SEED) == ["library"]
    assert village.destroyed("library") and fire.level("library") == 0
    assert "library" in fire.burnt() and events.latest(5, kind="place_destroyed")
    assert not fire.can_burn("library")  # a ruin does not burn again


def test_open_places_do_not_burn(world):
    assert fire.start("market", 50, 3, "test") == 0 and fire.burning() == {}


def test_a_fire_below_seventy_never_spreads(world):
    fire.start("library", 50, 3, "test")
    for r in range(4, 6):
        fire.on_round(r, "clear", SEED)  # 58, then 66
    assert set(fire.burning()) == {"library"}


def test_a_big_fire_spreads_only_to_close_buildings(world):
    village = get_village_manager()
    source = next(p for p in ("library", "press", "cafe", "workshop", "bank")
                  if [n for n in fire.neighbours(p) if fire.can_burn(n)])  # fmt: skip
    close = set(fire.neighbours(source))
    for r in range(4, 40):
        village.set_condition(source, 100)
        fire.start(source, 90, r, "test")
        fire.on_round(r, "clear", SEED)
        if len(fire.burning()) > 1:
            break
    assert len(fire.burning()) > 1 and set(fire.burning()) - {source} <= close


def test_heat_hurts_whoever_stands_at_a_big_fire(world):
    bodies.update("kodi", place="library", health=80)
    fire.start("library", 60, 3, "test")
    fire.on_round(4, "clear", SEED)  # 68: 3 health
    assert bodies.get("kodi").health == 77


async def test_four_strong_buckets_put_out_a_fire_found_at_forty(world):
    bodies.update("kodi", place="library", health=100, energy=90, fullness=90)
    fire.start("library", 40, 3, "test")
    for _ in range(4):
        items.add("bucket_of_water", "kodi")
    found = await _act(world, "kodi", *[call("douse_fire") for _ in range(4)])
    assert [c["refused"] for c in found[:4]] == [0, 0, 0, 0]
    assert "is out" in found[3]["result"] and fire.level("library") == 0
    assert items.count("kodi", "bucket") == 4  # the buckets are empty again


async def test_fetching_water_uses_the_buildings_spare_bucket_once(world):
    bodies.update("kodi", place="library")
    fire.start("library", 40, 3, "test")
    found = await _act(world, "kodi", call("fetch_water"), call("fetch_water"))
    assert found[0]["refused"] == 0 and found[1]["refused"] == 1
    assert items.count("kodi", "bucket_of_water") == 1


async def test_arson_needs_a_lighter_and_is_charged_as_a_crime(world):
    bodies.update("vince", place="workshop")
    items.add("lighter", "vince")
    found = await _act(world, "vince", call("set_fire"))
    assert found[0]["refused"] == 0 and fire.level("workshop") == 15
    arson = events.latest(5, kind="arson")[-1]
    assert enforcement.broken(arson) == "Arson"


def test_the_fire_tools_are_offered_only_near_a_fire(world):
    assert "fire_near" not in notice.flags(_run("kodi", "library"))
    fire.start("library", 20, 3, "test")
    assert "fire_near" in notice.flags(_run("kodi", "library"))
    items.add("lighter", "kodi")
    assert "has_lighter" in notice.flags(_run("kodi", "square"))


def test_an_empty_building_burning_at_night_raises_the_alarm_only_at_forty(world):
    night = 20  # 02:00 on day two
    for body in bodies.all_bodies():  # everyone asleep: nobody sees it start
        bodies.update(body.slug, status="asleep")
    fire.start("library", 20, night, "test")
    notice.on_round(night)
    assert not events.latest(5, kind="fire_alarm")
    fire.douse("library", -25)  # it grows to 45
    notice.on_round(night + 1)
    assert len(events.latest(5, kind="fire_alarm")) == 1
    notice.on_round(night + 2)
    assert len(events.latest(5, kind="fire_alarm")) == 1  # once


def test_the_random_fire_comes_once_a_day_at_most_and_never_in_older_saves(world):
    get_sim_settings_manager().set_values({"FIRE_CHANCE": 1.0})
    started = [fire_roll.roll(r, "clear", SEED) for r in range(0, 24)]
    assert len([p for p in started if p]) == 1
    get_sim_settings_manager().set_values({"FIRE_CHANCE": 0.0})
    for place in list(fire.burning()):
        fire.stop(place, 30, "test")
    assert all(fire_roll.roll(r, "clear", SEED) is None for r in range(24, 48))
    get_sim_settings_manager().reset()
