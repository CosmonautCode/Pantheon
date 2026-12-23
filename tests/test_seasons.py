"""Plan 39, feature 10: the year has four seasons. Winter snows, the land gives little, houses burn
wood, and cold is a real need that warns long before it kills."""

from __future__ import annotations

from dataclasses import replace

import pytest

from app import defaults
from app.fleet.runtime_service.functions import numbers
from app.foundation.common_service import agents, village_time
from app.foundation.common_service.models.tools import TurnRun
from app.foundation.common_service.text_budget import estimate_tokens
from app.foundation.database_service.repositories import bodies, events, items, world_state
from app.foundation.sim_settings_service import get_sim_settings_manager
from app.world.economy_service import get_economy_manager
from app.world.economy_service.functions import bank, payroll
from app.world.item_service import get_item_manager
from app.world.item_service.functions import firewood
from app.world.map_service import get_map_manager
from app.world.map_service.functions import weather
from app.world.needs_service import get_needs_manager
from app.world.village_service import get_village_manager
from app.world.village_service.functions import market
from app.world.work_service.functions import shift
from scripts.economy_model import runs
from scripts.economy_model import world as model

SPRING, SUMMER, AUTUMN, WINTER = (village_time.round_at(1 + 8 * n, 10) for n in range(4))


@pytest.fixture(autouse=True)
def _factory(world):
    for body in bodies.living():
        bodies.update(body.slug, fullness=90, energy=90)
    yield
    get_sim_settings_manager().reset()


def _at(round_no: int) -> None:
    world_state.set_value("round", round_no)
    for body in bodies.living():
        bodies.update(body.slug, needs_round=round_no)


def _hours(slug: str, start: int, count: int) -> None:
    """Only the cold: fullness and energy are kept up."""
    for round_no in range(start, start + count):
        if (body := bodies.get(slug)).is_dead:
            return
        bodies.update(slug, fullness=90, energy=90, sick=False)
        get_needs_manager().tick_all(round_no + 1)
        assert body


def test_the_year_is_four_seasons_of_eight_days(world):
    maps = get_map_manager()
    assert [maps.season(r) for r in (SPRING, SUMMER, AUTUMN, WINTER)] == [
        "spring", "summer", "autumn", "winter"]  # fmt: skip
    assert maps.season(WINTER + 8 * 24) == "spring"
    assert maps.describe_season(WINTER) == "Winter, day 1 of 8"
    assert maps.days_to_winter(AUTUMN) == 8 and maps.days_to_winter(WINTER) is None


def test_it_snows_in_winter_only_and_never_rains_then(world):
    year = [(r, weather.natural(seed, r)) for seed in range(6) for r in range(0, 32 * 24, 3)]
    winter = {kind for r, kind in year if get_map_manager().is_winter(r)}
    rest = {kind for r, kind in year if not get_map_manager().is_winter(r)}
    assert "snow" in winter and not winter & {"rain", "heatwave"}
    assert "snow" not in rest and {"rain", "heatwave"} <= rest


async def test_snow_settles_while_it_falls_and_melts_in_spring(world):
    maps = get_map_manager()
    maps.set_weather("snow", WINTER, 10)
    for r in range(WINTER, WINTER + 10):
        await maps.on_round(r)
    deep = maps.snow()
    assert deep == 80 and "Snow covers the ground" in maps.describe_season(WINTER)
    maps.set_weather("clear", WINTER + 8 * 24, 24)
    for r in range(WINTER + 8 * 24, WINTER + 8 * 24 + 14):
        await maps.on_round(r)
    assert maps.snow() == 0


def test_an_hour_outdoors_in_winter_costs_warmth_and_a_coat_halves_it(world):
    get_map_manager().set_weather("clear", WINTER, 48)
    _at(WINTER)
    bodies.update("rosa", place="port")
    bodies.update("jonas", place="farm")
    items.add("coat", "jonas")
    _hours("rosa", WINTER, 3)
    assert bodies.get("rosa").warmth == 82 and bodies.get("jonas").warmth == 91


def test_nobody_gets_cold_outside_winter(world):
    for start in (SPRING, SUMMER, AUTUMN):
        _at(start)
        bodies.update("rosa", place="port", warmth=50)
        _hours("rosa", start, 4)
        assert bodies.get("rosa").warmth == 100


def test_a_fire_warms_and_the_household_wood_burns_first(world):
    _at(WINTER)
    body = bodies.get("rosa")
    bodies.update("rosa", place=body.home_place, warmth=40, credits=20)
    for _ in range(2):
        items.add("firewood", "rosa", held_in="home")
    firewood.on_round(WINTER)
    assert get_village_manager().warm(body.home_place, WINTER)
    assert items.count("rosa", "firewood", "home") == 1 and bodies.get("rosa").credits == 20
    _hours("rosa", WINTER, 2)
    assert bodies.get("rosa").warmth == 90


def test_a_house_without_wood_buys_from_the_pile_and_a_poor_one_stays_cold(world):
    _at(WINTER)
    get_village_manager().add_wood(10)
    rosa, agnes = bodies.get("rosa"), bodies.get("agnes")
    bodies.update("rosa", place=rosa.home_place, credits=5)
    bodies.update("agnes", place=agnes.home_place, credits=0)
    before = get_economy_manager().treasury()
    firewood.on_round(WINTER)
    village = get_village_manager()
    assert village.warm(rosa.home_place, WINTER) and not village.warm(agnes.home_place, WINTER)
    assert bodies.get("rosa").credits == 4 and get_economy_manager().treasury() >= before + 1


def test_cold_warns_for_a_day_before_it_kills(world):
    get_map_manager().set_weather("clear", WINTER, 200)
    _at(WINTER)
    bodies.update("rosa", place="port")
    hours = 0
    warned = None
    while not bodies.get("rosa").is_dead and hours < 100:
        _hours("rosa", WINTER + hours, 1)
        hours += 1
        if warned is None and "FREEZING" in get_needs_manager().describe(bodies.get("rosa")):
            warned = hours
    assert bodies.get("rosa").is_dead and 24 <= hours - warned <= 40
    told = [e["text"] for e in events.latest(300) if e["kind"] == "freezing"]
    assert told and "Rosa" in told[0]
    assert "the cold" in next(e["text"] for e in events.latest(300, kind="died"))


def test_freezing_is_an_emergency_and_costs_no_words_when_warm(world):
    needs = get_needs_manager()
    warm = bodies.get("rosa")
    bodies.update("rosa", warmth=10)
    assert needs.urgent(bodies.get("rosa")) and not needs.urgent(warm)
    assert "warm" not in needs.describe(warm)




def test_the_farm_gives_most_in_autumn_and_least_in_winter(world):
    maps = get_map_manager()
    shares = [maps.season_yield("farm", r) for r in (SPRING, SUMMER, AUTUMN, WINTER)]
    assert max(shares) == shares[2] and min(shares) == shares[3] > 0
    bodies.update("jonas", place="farm")
    note = shift._goods("jonas", "farm", "jonas", False, WINTER)
    assert "logs for the village pile" in note and get_village_manager().wood_pile() == 4


def test_public_works_cut_wood_in_winter(world):
    note = shift._goods("moba", "farm", None, True, WINTER)
    assert note == " You cut 4 logs for the village pile."


def test_the_pile_is_bought_only_until_it_is_full(world):
    village = get_village_manager()
    assert village.add_wood(500) == defaults.FIREWOOD["pile"] and village.add_wood(4) == 0


async def test_the_clerk_counts_the_stores_before_winter(world):
    last_day = village_time.round_at(24, 8)
    await get_item_manager().on_round(last_day)
    told = events.latest(5, kind="stores_counted")
    assert told and "Winter comes in 1 day." in told[-1]["text"]
    assert {"food", "wood"} <= set(told[-1]["data"])


def test_gathering_wood_is_offered_in_autumn_and_winter_only(world):
    run = TurnRun(slug="rosa", round=0, turn_id=1, kind="regular", calls_left=5, minutes_left=60,
                  place="farm")  # fmt: skip
    offered = []
    for r in (SPRING, SUMMER, AUTUMN, WINTER):
        world_state.set_value("round", r)
        offered.append("cold_season" in get_item_manager().flags(run))
    assert offered == [False, False, True, True]


def test_what_a_villager_reads_about_the_cold_stays_short(world):
    with agents.use("rosa"):
        bodies.update("rosa", warmth=10)
        lines = firewood.todo("rosa", WINTER) + [get_map_manager().describe_season(WINTER)]
    assert estimate_tokens(" ".join(lines)) <= 75 and firewood.todo("rosa", SPRING) == []


def test_the_boat_brings_coats_when_it_is_cold(world):
    world_state.set_value("round", SUMMER)
    assert "coat" not in market.unload()
    world_state.set_value("round", AUTUMN)
    assert market.unload()["coat"] == 3


def test_an_older_save_has_no_winter(world):
    before = [weather.natural(3, r) for r in range(0, 900, 3)]
    world_state.set_value("numbers", "doc35")
    numbers.pin(populated=True)
    maps = get_map_manager()
    assert maps.season(WINTER) is None and maps.describe_season(WINTER) == ""
    assert not maps.is_winter(WINTER) and maps.season_yield("farm", WINTER) == 1.0
    old = [weather.natural(3, r) for r in range(0, 900, 3)]
    assert "snow" not in old and old != before


@pytest.mark.parametrize("name", ["default", "democracy"])
def test_a_normal_village_lives_through_the_year(name):
    for seed in (1, 2, 3):
        rules = replace(runs.preset(name), seed=seed, days=40, season_days=8)
        played = model.run(rules)
        assert all(v.alive for v in played.v.values()), (name, seed)


def test_the_treasury_pays_the_banker_when_the_bank_cannot(world, monkeypatch):
    monkeypatch.setattr(payroll.workday, "day_share", lambda *a: 1.0)
    monkeypatch.setattr(payroll.register, "keeper_of", lambda place: "hugo")
    bank.add_reserve(-bank.reserve())
    cash, treasury = bodies.get("hugo").credits, get_economy_manager().treasury()
    payroll._banker_wage(12, {})
    assert bodies.get("hugo").credits == cash + 12
    assert get_economy_manager().treasury() == treasury - 12
    world_state.set_value("treasury", 0)
    payroll._banker_wage(36, {})
    assert events.latest(1)[0]["kind"] == "salary_unpaid"


async def test_snow_lies_all_winter_through_dry_hours(world):
    maps = get_map_manager()
    maps.set_weather("snow", WINTER, 4)
    for r in range(WINTER, WINTER + 4):
        await maps.on_round(r)
    maps.set_weather("clear", WINTER + 4, 48)
    for r in range(WINTER + 4, WINTER + 52):
        await maps.on_round(r)
    assert maps.snow() == 32


def test_every_winter_comes_in_with_snow_on_its_first_day(world):
    first = [r for r in range(WINTER - 24, WINTER + 48)
             if village_time.day_of(r) == village_time.day_of(WINTER)]  # fmt: skip
    for seed in range(6):
        assert {weather.natural(seed, r) for r in first} == {"snow"}


def test_a_world_that_starts_in_winter_starts_under_snow(world):
    get_sim_settings_manager().set_values({"FIRST_SEASON": "winter"})
    maps = get_map_manager()
    maps.begin_snow(0)
    assert maps.snow() == 60 and "Snow covers the ground" in maps.describe_season(0)
