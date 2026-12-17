"""Doc 35 section 6: neglected places and roads grow over (faster with fewer than 5 alive), and
after the end the island can be watched going back to nature with no model calls."""

from __future__ import annotations

import asyncio
import json

from app.foundation.common_service import agents
from app.foundation.database_service.repositories import bodies, world_state
from app.foundation.sim_settings_service import get_sim_settings_manager
from app.sim.turn_service.functions import ending, timelapse
from app.world.village_service import get_village_manager
from app.world.village_service.functions import conditions, overgrowth


def _empty(place: str) -> None:
    for body in bodies.at_place(place):
        bodies.update(body.slug, place="square")


def test_an_unvisited_place_grows_over_after_two_days(world):
    _empty("library")
    for r in range(1, overgrowth.NEGLECT + 2):
        overgrowth.on_hour(r)
    assert overgrowth.level("library") >= 1


def test_a_visited_place_stays_clear(world):
    bodies.update("odette", place="library")
    for r in range(1, overgrowth.NEGLECT + 10):
        overgrowth.on_hour(r)
    assert overgrowth.level("library") == 0


def test_growth_is_three_times_faster_with_fewer_than_five_alive(world):
    _empty("library")
    living = [b for b in bodies.all_bodies() if not agents.is_player(b.slug)]
    for body in living[3:]:
        bodies.update(body.slug, status="dead")
    for r in range(1, overgrowth.NEGLECT + 3):
        overgrowth.on_hour(r)
    assert overgrowth.level("library") >= 3 * 2


def test_heavy_overgrowth_wears_past_the_floor(world):
    found = overgrowth.state()
    found["places"]["library"] = 90
    found["visited"]["library"] = -1000
    world_state.set_value("overgrowth", json.dumps(found))
    conditions.set_value("library", 10)
    _empty("library")
    overgrowth.on_hour(1)
    assert conditions.get("library") == 9


def test_older_saves_do_not_grow_over(world):
    get_sim_settings_manager().set_values({"OVERGROWTH": False})
    _empty("library")
    for r in range(1, overgrowth.NEGLECT + 10):
        overgrowth.on_hour(r)
    assert overgrowth.level("library") == 0
    get_sim_settings_manager().reset()


def test_clearing_weeds_cuts_it_back(world):
    found = overgrowth.state()
    found["places"]["park"] = 50
    world_state.set_value("overgrowth", json.dumps(found))
    assert get_village_manager().clear_overgrowth("park", 30, 5) == 20


def test_the_snapshot_sends_overgrowth(world):
    found = overgrowth.state()
    found["places"]["park"] = 40
    found["roads"] = {"3,4": 30, "5,5": 10}
    world_state.set_value("overgrowth", json.dumps(found))
    snap = get_village_manager().snapshot(include_map=False)
    assert snap["place_states"]["park"]["overgrowth"] == 40
    assert snap["overgrown_roads"] == {"3,4": 30}


async def test_the_timelapse_plays_only_after_the_end_and_calls_no_model(world):
    assert not timelapse.start()  # the world has not ended
    for body in bodies.all_bodies():
        if not agents.is_player(body.slug):
            bodies.update(body.slug, status="dead")
    assert ending.check(5)
    before, asked = get_village_manager().current_round(), len(world.seen)
    assert timelapse.start()
    await asyncio.sleep(timelapse.PACE * 5)
    await timelapse.stop()
    assert get_village_manager().current_round() > before
    assert len(world.seen) == asked  # no model was asked anything
