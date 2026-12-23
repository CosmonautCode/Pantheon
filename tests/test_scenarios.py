"""Plan 39, feature 18: a scenario is a start to watch. It books its story, holds back the
Overseer's powers until its last day, and has no goal: nobody wins or loses."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.fleet.library_service import get_library_manager
from app.fleet.runtime_service import get_runtime_manager
from app.fleet.runtime_service.functions import simulations
from app.foundation.app_settings_service import get_app_settings_manager
from app.foundation.common_service import village_time
from app.foundation.database_service.repositories import bodies, events, scripts, world_state
from app.foundation.sim_settings_service import get_sim_settings_manager
from app.main import create_app
from app.sim.narrator_service.functions import scripts as scheduled
from app.sim.narrator_service.functions import world_events
from app.sim.scenario_service import ScenarioData, get_scenario_manager
from app.sim.scenario_service.functions import metrics
from app.world.governance_service import get_governance_manager
from app.world.map_service import get_map_manager
from app.world.village_service import get_village_manager

BUILT_IN = [s.key for s in get_scenario_manager().built_in()]
SMALL = {"key": "small", "label": "Small", "villagers": ["mira", "jonas", "rex"], "days": 2,
         "end_hour": 8, "powers": ["thought"]}  # fmt: skip


@pytest.fixture
def play(settings, fake):
    """Start a scenario as the app does, without its clock."""

    def start(data: ScenarioData) -> str:
        manager, app = get_scenario_manager(), get_app_settings_manager()
        app.open(settings.APP_PATH)
        sim_id, own, _map = simulations.create(
            settings, data.label, data.map, data.seed, manager.settings_of(data), data.villagers,
            scenario=data.key)  # fmt: skip
        get_runtime_manager().open(own)
        simulations.set_open(sim_id, own)
        manager.begin(data, 0)
        return sim_id

    yield start
    simulations.set_open(None, None)


async def _at(day: int, hour: int) -> dict:
    """The clock stands at this hour; the scenario looks at the village."""
    round_no = village_time.round_at(day, hour)
    world_state.set_value("round", round_no)
    await get_scenario_manager().after_round(round_no)
    return get_scenario_manager().view(round_no)


def _kill(*slugs: str) -> None:
    for slug in slugs:
        bodies.update(slug, status="dead", health=0)


@pytest.mark.parametrize("key", BUILT_IN)
def test_every_built_in_scenario_starts_and_all_its_steps_happen(play, key):
    data = next(s for s in get_scenario_manager().built_in() if s.key == key)
    assert get_scenario_manager().problems(data) == []
    play(data)
    view = get_scenario_manager().view(0)
    assert view["status"] == "playing" and "win" not in view
    for step in scripts.all_scripts():
        world_state.set_value("round", step["at_round"])
        scheduled.run_due(step["at_round"])
    found = scripts.all_scripts()
    assert len(found) == len(data.steps)
    assert [s["result"] for s in found if s["status"] == "failed"] == []


def test_the_five_begin_as_their_story_says(play):
    data = {s.key: s for s in get_scenario_manager().built_in()}
    play(data["the-usurper"])
    assert get_governance_manager().politics(0)["regime"] == "dictatorship"
    play(data["two-houses"])
    feud = [["jonas", "tilly", "mira"], ["rosa", "silas", "nell"]]
    assert metrics.value("bond", feud) < -30
    play(data["the-long-winter"])
    assert "Winter, day 1 of 30" in get_map_manager().describe_season(0)


async def test_a_scenario_has_no_goal_and_the_world_goes_on_after_its_last_day(play):
    play(ScenarioData(**SMALL))
    get_village_manager().set_paused(False)
    _kill("rex", "jonas")
    assert (await _at(1, 20))["status"] == "playing"
    assert (await _at(2, 8))["status"] == "told"
    assert not get_village_manager().snapshot(include_map=False)["paused"]
    await _at(3, 8)
    assert len(events.latest(50, kind="scenario_over")) == 1


def test_an_old_scenario_file_with_goals_still_plays(play):
    old = {**SMALL, "win": [{"metric": "living", "op": ">=", "value": 2}], "early": 1,
           "medals": {"metric": "living", "silver": 2, "gold": 3}}  # fmt: skip
    play(ScenarioData(**old))
    assert get_scenario_manager().view(0)["status"] == "playing"


async def test_the_overseer_gets_the_held_back_powers_when_it_is_over(play, settings):
    play(ScenarioData(**SMALL))
    client = TestClient(create_app(settings, owns_world=False))
    cure = {"action": "cure_outbreak", "message": "x"}
    whisper = {"action": "thought", "agent": "mira", "message": "Stay in."}
    assert client.post("/api/overseer/god", json=cure).status_code == 403
    assert client.post("/api/overseer/god", json=whisper).status_code == 200
    assert client.post("/api/overseer/world_event", json={"kind": "bounty"}).status_code == 403
    await _at(2, 8)
    assert client.post("/api/overseer/god", json=cure).status_code == 200
    assert client.get("/api/scenarios/now").json()["scenario"]["status"] == "told"


def test_a_world_without_a_scenario_has_no_goal_and_every_power(world):
    assert get_scenario_manager().view(0) is None
    assert get_scenario_manager().allowed("cure_outbreak")


def test_a_sick_ship_makes_people_sick_unless_the_harbour_is_closed(world):
    world_events.trigger("plague_boat", 3)
    assert sum(b.sick for b in bodies.living()) == 2
    get_village_manager().close_for("port", 100)
    world_events.trigger("plague_boat", 27)
    assert sum(b.sick for b in bodies.living()) == 2


def test_your_own_scenario_is_kept_in_the_library_and_a_broken_one_is_refused(settings, fake):
    library, root = get_library_manager(), settings.LIBRARY_DIR
    saved = library.save_scenario(root, ScenarioData(**{**SMALL, "label": "Last Light"}))
    assert saved.key == "last-light-2" and library.scenario(root, saved.key).label == "Last Light"
    for bad in ({"win": [{"metric": "luck", "value": 1}]}, {"values": {"NO_SUCH": 1}},
                {"map": "atlantis"}, {"government": "anarchy"},
                {"steps": [{"title": "x", "action": "rm"}]}):  # fmt: skip
        with pytest.raises(ValueError):
            library.save_scenario(root, ScenarioData(**{**SMALL, **bad}))
    assert library.delete_scenario(root, saved.key)
    assert saved.key not in {s.key for s in library.scenarios(root)}


def test_the_first_season_can_be_winter(world):
    get_sim_settings_manager().set_values({"FIRST_SEASON": "winter"})
    maps = get_map_manager()
    assert maps.describe_season(0).startswith("Winter")
    assert maps.describe_season(village_time.round_at(9, 8)).startswith("Spring")
