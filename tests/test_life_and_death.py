"""The Overseer's hand on life and death: health 0 kills at once, the ending popup has its stats,
an empty island can run on, and villagers can be taken out of the simulation and brought back."""

from __future__ import annotations

import asyncio
import logging

import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.fleet.runtime_service import get_runtime_manager
from app.foundation.database_service.repositories import bodies, events, items, town, world_state
from app.insight.analytics_service import get_analytics_manager
from app.insight.inspect_service import get_inspect_manager
from app.main import create_app
from app.sim.narrator_service import get_narrator_manager
from app.sim.turn_service import get_turn_manager
from app.sim.turn_service.functions import clock_loop
from app.world.disaster_service import get_disaster_manager
from app.world.economy_service import get_economy_manager
from app.world.needs_service import get_needs_manager
from app.world.village_service import get_village_manager
from tests.fakes import call

END = [call("end_turn", mood="fine", intention="carry on")]


def _strike(agent: str | None) -> None:
    get_narrator_manager().god("influence", agent=agent, stat="health", amount=-100, message="")


def _remove(agent: str | None) -> None:
    get_narrator_manager().god("remove_villager", agent=agent, message="")


def _shown() -> set[str]:
    return {b["slug"] for b in get_village_manager().snapshot(include_map=False)["agents"]}


def test_a_villager_whose_health_the_overseer_takes_dies_at_once_even_while_paused(world):
    get_village_manager().set_paused(True)
    _strike("Rex")
    assert bodies.get("rex").is_dead
    assert "Themis" in events.latest(5, kind="died")[-1]["data"]["why"]
    assert get_turn_manager().ending() is None  # the others live


def test_a_curse_that_leaves_some_health_kills_nobody(world):
    get_narrator_manager().god("influence", agent=None, stat="health", amount=-50, message="")
    assert not [b for b in bodies.all_bodies() if b.is_dead]


def test_striking_everyone_ends_the_world_at_once(world):
    _strike(None)
    assert "17 by the will of Themis" in get_turn_manager().ending()["reason"]
    assert get_village_manager().is_paused()


def test_a_zombie_struck_down_is_dead_and_no_longer_a_zombie(world):
    get_disaster_manager().start_outbreak("rex", 0)
    bodies.update("rex", status="zombie")
    _strike("Rex")
    assert bodies.get("rex").is_dead
    get_disaster_manager().forget("rex")
    assert "rex" not in get_village_manager().snapshot(include_map=False)["infected"]


async def test_the_ending_has_its_stats_after_an_hour_with_nobody_alive(world):
    for body in bodies.all_bodies():  # they die of hunger within the hour, as in a real run
        bodies.update(body.slug, health=1, fullness=0, needs_round=0)
    world_state.set_value("round", 1)
    await get_turn_manager().run_round()
    assert get_turn_manager().check_ending(1)
    found = get_analytics_manager().ending()
    assert found["ended"] and len(found["stats"]["cards"]) == 7
    assert found["stats"]["charts"]["living"][-1] == 0


async def test_an_ended_world_runs_on_empty_when_play_is_pressed(world, monkeypatch):
    monkeypatch.setattr(clock_loop, "EMPTY_PACE", 0.01)
    _strike(None)
    village, turns = get_village_manager(), get_turn_manager()
    before = village.current_round()
    turns.start(0.0)
    await asyncio.sleep(0.05)
    assert village.current_round() == before  # ended: it stands still
    get_runtime_manager().resume()
    await asyncio.sleep(1.0)
    await turns.stop()
    assert village.current_round() > before + 1
    assert turns.ending() is None and not village.is_paused()
    assert '"reason"' in world_state.get("endings")  # the ending is kept


async def test_empty_days_wear_the_island_without_errors_or_model_calls(world, caplog):
    _strike(None)
    get_runtime_manager().resume()
    started = get_village_manager().condition("library")
    with caplog.at_level(logging.ERROR):
        for _ in range(80):
            await get_turn_manager().run_round()
            assert not get_turn_manager().check_ending(get_village_manager().current_round())
    assert not caplog.records
    assert not world.seen
    assert get_village_manager().condition("library") < started


def test_the_world_can_end_again_after_new_villagers_have_lived_in_it(world):
    _strike(None)
    get_runtime_manager().resume()
    get_narrator_manager().revive("mira")
    assert not get_turn_manager().check_ending(5)
    _strike("Mira")
    assert get_turn_manager().ending() is not None


def test_taking_away_the_dead_clears_every_body_and_keeps_the_living(world):
    _strike("Rex")
    _strike("Mira")
    _remove(None)
    assert not {"rex", "mira"} & _shown() and "tilly" in _shown()
    assert not bodies.dead_at("clinic") and not get_narrator_manager().dead()
    assert "rex" not in {a["slug"] for a in get_inspect_manager().agents()}
    with pytest.raises(ValueError, match="no dead"):
        _remove(None)


def test_taking_away_a_living_governor_leaves_the_seat_and_the_cash_behind(world):
    town.set_office("mayor", "cyrus", 0)
    place = bodies.get("cyrus").place
    total = get_economy_manager().money_supply()["total"]
    _remove("Cyrus")
    assert "cyrus" not in _shown() and town.holder("mayor") is None
    assert get_economy_manager().money_supply()["total"] == total
    assert not items.held("cyrus") and place
    assert not events.latest(5, kind="died")


def test_taking_away_the_last_villagers_ends_the_world(world):
    for body in list(bodies.all_bodies()):
        _remove(body.name)
    assert get_turn_manager().ending() is not None and not _shown()


def test_someone_taken_away_can_be_brought_back_by_boat(world, settings):
    _remove("Rex")
    assert "rex" in [c["slug"] for c in get_runtime_manager().newcomers(settings)]
    get_runtime_manager().bring_newcomer(settings, "rex")
    rex = bodies.get("rex")
    assert rex.status == "awake" and rex.place == "port" and rex.health == 100
    assert "rex" not in [c["slug"] for c in get_runtime_manager().newcomers(settings)]


def test_reopening_the_world_does_not_bring_back_those_taken_away(world, settings):
    _remove("Rex")
    get_runtime_manager().open(settings)
    assert "rex" not in _shown()


async def test_someone_struck_down_in_their_own_turn_acts_no_more(world):
    place = bodies.get("rex").place
    world.script["rex"] = [[call("look_around")], [call("go_to", place="market")], END]
    get_needs_manager().die(bodies.get("rex"), 2, "a test")
    await get_turn_manager().run_turn("rex", "regular", 2)
    assert bodies.get("rex").place == place


def test_the_overseer_page_can_bring_in_revive_and_take_away(settings, fake, monkeypatch):
    monkeypatch.setattr("app.main.get_settings", lambda: settings)
    with TestClient(create_app()) as client:
        post = lambda url, **body: client.post(f"/api/overseer/{url}", json=body)  # noqa: E731
        assert post("god", action="influence", stat="health", amount=-100, message="").is_success
        ended = client.get("/api/world/ending").json()
        assert ended["ended"] and ended["stats"]["cards"]
        assert post("god", action="remove_villager", agent="rex", message="").is_success
        assert post("newcomer", slug="rex").is_success
        assert post("revive", slug="mira").is_success
        assert not client.get("/api/world/ending").json()["ended"]
        assert post("god", action="remove_villager", agent="nobody", message="").status_code == 422
    get_settings.cache_clear()
