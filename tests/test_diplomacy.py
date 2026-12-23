"""Plan 39, Diplomacy (the user's choices of 2026-12-23): Malden and Altis, a relation in seven
levels, Altis's help priced and timed by it, Altis's events, its war letters and its rifles."""

from __future__ import annotations

import json

import pytest

from app.foundation.database_service.repositories import (
    bodies,
    events,
    hall_store,
    items,
    town,
    world_state,
)
from app.sim.turn_service import get_turn_manager
from app.world.economy_service import get_economy_manager
from app.world.item_service import get_item_manager
from app.world.item_service.functions import catalogue
from app.world.neighbour_service import get_neighbour_manager
from app.world.neighbour_service.functions import altis, altis_letters, levels, state, treaties
from app.world.village_service import get_village_manager
from app.world.village_service.functions import market
from tests.fakes import call


class _Always:
    """A random source that makes every event start, at its shortest."""

    def random(self) -> float:
        return 0.0

    def randint(self, low: int, _high: int) -> int:
        return low

    def choice(self, options):
        return options[0]


def _altis(**changes: object) -> dict:
    found = {**state.load("altis"), **changes}
    state.save(found)
    return found


@pytest.mark.parametrize(("regard", "level"), [
    (-100, "Hostile"), (-76, "Hostile"), (-75, "Dismissive"), (-26, "Wary"), (-25, "Neutral"),
    (24, "Neutral"), (25, "Cooperative"), (74, "Friendly"), (75, "Allied"), (100, "Allied"),
])  # fmt: skip
def test_a_relation_has_seven_levels_three_each_side_of_neutral(regard, level):
    assert levels.level_of(regard) == level


def test_a_world_from_the_days_of_kastri_has_malden_with_its_figures(world):
    old = {k: v for k, v in state.load().items() if k not in ("id", "full")}
    world_state.set_value("neighbour", json.dumps({**old, "name": "Kastri", "people": 300}))
    found = state.load()
    assert (found["id"], found["name"], found["full"], found["people"]) == (
        "malden", "Malden", "Malden Free Traders", 300)
    assert [n["id"] for n in get_neighbour_manager().view(0)] == ["malden", "altis"]


def test_altis_help_costs_and_takes_what_the_relation_and_its_troubles_say(world):
    abroad = get_neighbour_manager()
    _altis(regard=80)
    assert abroad.aid_terms("food", 1, 2) == (0.3, 1)
    _altis(regard=-80)
    assert abroad.aid_terms("food", 1, 2) == (2.0, 8)
    _altis(regard=0, events={"war": 50, "plague": 50}, signed=["aid"])
    share, hours = abroad.aid_terms("medics", 1, 2)
    assert share == pytest.approx(1.0 * 0.8 * 1.5) and hours == 2 + 2 + 3
    assert abroad.aid_terms("food", 60, 2) == (pytest.approx(0.8), 2)  # the troubles are over


def test_paying_for_altis_help_is_a_flight_more_and_a_little_more_regard(world):
    _altis(regard=10)
    get_neighbour_manager().aid_paid(250)
    found = state.load("altis")
    assert (found["flights"], found["paid"], found["regard"]) == (1, 250, 12)


def test_an_altis_event_is_island_news_and_a_strike_halves_the_boat(world):
    found = state.load("altis")
    altis.day(found, 5, _Always())
    assert set(found["events"]) == set(altis.EVENTS) and found["war"] == {
        "levied": False, "armed": False}
    news = " ".join(e["text"] for e in events.latest(20, kind="abroad_news"))
    assert "at war" in news and "strike" in news
    full = market.manifest()
    cargo = market.unload()
    assert cargo == {k: round(n / 2) for k, n in full.items() if round(n / 2) > 0}
    found["events"] = {"strike": 6}
    altis.day(found, 6, _Always())  # it ends, and another starts the same morning
    assert any("back at work" in e["text"] for e in events.latest(20, kind="abroad_news"))


def test_a_good_harvest_in_altis_makes_only_food_cheaper(world):
    _altis(events={"harvest": 99})
    abroad = get_neighbour_manager()
    assert abroad.import_factor(5, food=True) == pytest.approx(0.85)
    assert abroad.import_factor(5, food=False) == pytest.approx(1.0)


def test_treaties_with_each_nation_are_their_own(world):
    altis_state, malden = state.load("altis"), state.load()
    treaties.sign(altis_state, "aid", 1)
    assert treaties.in_force("altis") and not treaties.in_force("malden")
    treaties.sign(malden, "aid", 2)
    assert set(treaties.in_force("malden")) == set(treaties.in_force("altis")) == {"aid"}
    assert "Help in need from Altis" in " ".join(law["text"] for law in town.laws_of("treaty"))


async def test_a_war_brings_a_levy_then_rifles_the_governor_hands_out(world):
    town.set_office("mayor", "cyrus", 0)
    found = _altis(regard=0, war={"levied": False, "armed": False}, events={"war": 500})
    altis_letters.open_one(found, 20, _Always())
    assert found["letter"]["kind"] == "war_levy"
    had = get_economy_manager().treasury()
    altis_letters.answer(found, True, 21)
    assert get_economy_manager().treasury() == had - 120 and found["regard"] == 10
    altis_letters.open_one(found, 40, _Always())
    assert found["letter"]["kind"] == "arms"
    altis_letters.answer(found, True, 41)
    state.save(found)
    assert hall_store.count("m16") == altis_letters.ARMS  # real items in the hall's store
    assert get_item_manager().place_stock("town_hall") == {"m16": altis_letters.ARMS}
    assert "M16" in get_neighbour_manager().todo("cyrus")[-1]
    bodies.update("cyrus", place="town_hall")
    world.script["cyrus"] = [[call("issue_arms", villager="Rex")],
                             [call("end_turn", mood="fine", intention="carry on")]]  # fmt: skip
    await get_turn_manager().run_turn("cyrus", "regular", 50)
    assert items.holders("m16") == ["rex"]
    assert hall_store.count("m16") == altis_letters.ARMS - 1


def test_the_m16_kills_whoever_it_is_used_on_and_shows_at_the_hip(world):
    rifle = catalogue.ITEMS["m16"]
    assert rifle.target["health"] <= -100 and not rifle.consumed
    items.add("m16", "mira")
    assert get_village_manager().snapshot(include_map=False)["guns"].get("mira") == "m16"
