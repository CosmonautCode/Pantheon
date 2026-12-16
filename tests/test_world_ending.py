"""Doc 34 section 3: the world ends when no villager is left alive (the player does not count)."""

from __future__ import annotations

import asyncio

from app.fleet.runtime_service.functions import simulations
from app.foundation.common_service import agents
from app.foundation.database_service.repositories import bodies, events, world_state
from app.insight.analytics_service import get_analytics_manager
from app.sim.turn_service import get_turn_manager
from app.world.needs_service import get_needs_manager
from app.world.village_service import get_village_manager


def _kill(slugs, why: str = "their health gave out", round_no: int = 30) -> None:
    for slug in slugs:
        bodies.update(slug, health=0)
        get_needs_manager().die(bodies.get(slug), round_no, why)


def _villagers() -> list[str]:
    return [b.slug for b in bodies.all_bodies() if not agents.is_player(b.slug)]


def test_the_world_does_not_end_while_one_villager_lives(world):
    _kill(_villagers()[1:])
    assert not get_turn_manager().check_ending(30)
    assert get_turn_manager().ending() is None


def test_the_world_ends_when_the_last_villager_dies_even_if_the_player_lives(world):
    _kill(_villagers())
    assert get_turn_manager().check_ending(30)
    found = get_turn_manager().ending()
    assert found["round"] == 30 and found["day"] >= 0
    assert get_village_manager().is_paused()
    assert events.latest(3, kind="world_ended")


def test_the_ending_reason_counts_deaths_by_cause(world):
    slugs = _villagers()
    _kill(slugs[:-1])
    _kill(slugs[-1:], why=f"killed by {agents.name_of(slugs[0])}", round_no=40)
    get_turn_manager().check_ending(40)
    reason = get_turn_manager().ending()["reason"]
    assert f"{len(slugs) - 1} of hunger or illness" in reason
    assert "1 by violence" in reason
    assert f"The last was {agents.name_of(slugs[-1])}" in reason


async def test_an_ended_world_does_not_play_even_when_stepped(world):
    _kill(_villagers())
    get_turn_manager().check_ending(30)
    before = get_village_manager().current_round()
    manager = get_turn_manager()
    manager.start(0.01)
    manager.step(3)
    await asyncio.sleep(0.2)
    await manager.stop()
    assert get_village_manager().current_round() == before


def test_the_ending_view_returns_the_stats_once_the_world_has_ended(world):
    assert get_analytics_manager().ending() == {"ended": False}
    _kill(_villagers())
    get_turn_manager().check_ending(30)
    found = get_analytics_manager().ending()
    assert found["ended"] and found["reason"].startswith("Every villager has died")
    titles = [c["title"] for c in found["stats"]["cards"]]
    assert titles == ["The run", "The people", "Food", "Money", "Talk", "Government", "Trouble"]
    assert set(found["stats"]["charts"]) == {"days", "living", "fullness", "cash"}
    assert world_state.get("ending_stats")  # kept once the world has ended


def test_clearing_the_ending_keeps_it_in_the_history(world):
    _kill(_villagers())
    get_turn_manager().check_ending(30)
    get_turn_manager().clear_ending()
    assert get_turn_manager().ending() is None
    assert '"round": 30' in world_state.get("endings")


def test_the_save_list_marks_an_ended_world(world, settings):
    folder = settings.SIMS_DIR / "ended-1"
    folder.mkdir(parents=True)
    (folder / "meta.json").write_text('{"id": "ended-1", "created": 1}', encoding="utf-8")
    simulations.set_open("ended-1", settings)
    _kill(_villagers())
    get_turn_manager().check_ending(30)
    simulations.touch()
    day = get_turn_manager().ending()["day"]
    assert simulations.meta(settings, "ended-1")["ended_day"] == day
    get_turn_manager().clear_ending()
    simulations.touch()
    assert simulations.meta(settings, "ended-1")["ended_day"] is None
    simulations.set_open(None, None)
