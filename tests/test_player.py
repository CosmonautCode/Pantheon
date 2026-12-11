"""Plan 27: the user plays their own villager with the villagers' tools and budget."""

from __future__ import annotations

import asyncio

import pytest

from app.fleet.registry_service import get_registry_manager
from app.fleet.runtime_service import get_runtime_manager
from app.foundation.common_service import agents
from app.foundation.common_service.agents import PLAYER
from app.foundation.database_service.repositories import bodies, events, relationships, turns
from app.sim.turn_service import get_turn_manager
from app.sim.turn_service.functions import pipeline, player, scheduler
from app.sim.turn_service.service import NotYourTurn
from app.world.map_service import get_map_manager
from app.world.needs_service import get_needs_manager
from tests.fakes import call


def _join(settings, name: str = "Ada Vale") -> dict:
    return get_runtime_manager().join_player(settings, name, "#336699")


async def _start(kind: str = "regular", trigger=None) -> asyncio.Task:
    task = asyncio.create_task(scheduler.take_turn(PLAYER, kind, 0, trigger))
    for _ in range(200):
        if get_turn_manager().player_turn() is not None:
            return task
        await asyncio.sleep(0.01)
    raise AssertionError("the player turn did not open")


async def test_joining_gives_the_user_a_body_at_a_free_house_that_villagers_know(world, settings):
    joined = _join(settings)
    body = bodies.get(PLAYER)
    assert body.name == "Ada Vale" and body.place == f"home_{joined['home']}"
    assert get_map_manager().place(body.place) is not None
    assert PLAYER in {p.slug for p in get_registry_manager().agents()}
    with agents.use("mira"):
        assert relationships.get(PLAYER) is not None


async def test_a_villager_name_cannot_be_taken(world, settings):
    with pytest.raises(ValueError):
        _join(settings, "Mira Lane")


async def test_the_user_acts_with_the_same_tools_and_the_turn_waits_for_them(world, settings):
    _join(settings)
    bodies.update(PLAYER, place="cafe")
    bodies.update("tilly", place="cafe")
    task = await _start()
    view = get_turn_manager().player_view()
    offered = {t["name"] for t in view["tools"]}
    assert "say_to" in offered and "end_turn" not in offered
    assert view["turn"]["actions_left"] == 10
    result = await get_turn_manager().player_act("say_to", {"villager": "Tilly", "text": "Hi!"})
    assert "Tilly" in result or "Hi" in result
    assert get_turn_manager().player_turn()["actions_left"] == 9
    assert not task.done()
    get_turn_manager().player_end("cheerful", "buy a coffee")
    outcome = await asyncio.wait_for(task, 2)
    assert outcome.status == "done" and outcome.events
    assert bodies.get(PLAYER).intention == "buy a coffee"
    said = [e for e in events.latest(20) if e["kind"] == "said" and e["actor"] == PLAYER]
    assert said and said[0]["target"] == "tilly"
    with agents.use(PLAYER):
        assert [c["name"] for c in turns.calls_of(outcome.turn_id)] == ["say_to"]


async def test_a_tool_that_is_not_open_here_is_refused_before_it_runs(world, settings):
    _join(settings)
    task = await _start()
    with pytest.raises(ValueError):
        await get_turn_manager().player_act("speak_to_all", {"text": "hello"})
    with pytest.raises(ValueError):
        await get_turn_manager().player_act("say_to", {"villager": "Tilly"})  # no text
    assert get_turn_manager().player_turn()["actions_left"] == 10
    get_turn_manager().player_end()
    await asyncio.wait_for(task, 2)


async def test_acting_outside_your_turn_is_refused(world, settings):
    _join(settings)
    with pytest.raises(NotYourTurn):
        await get_turn_manager().player_act("look_around", {})


async def test_a_short_turn_ends_by_itself_when_its_actions_are_spent(world, settings):
    _join(settings)
    task = await _start("reaction")
    assert get_turn_manager().player_turn()["actions_left"] == 2
    await get_turn_manager().player_act("look_around", {})
    await get_turn_manager().player_act("look_around", {})
    outcome = await asyncio.wait_for(task, 2)
    assert outcome.status == "done"
    assert get_turn_manager().player_turn() is None


async def test_an_idle_turn_ends_when_its_time_runs_out(world, settings, monkeypatch):
    monkeypatch.setattr(player, "_turn_seconds", 0.5)
    _join(settings)
    task = await _start()
    outcome = await asyncio.wait_for(task, 3)
    assert outcome.status == "done" and not outcome.events
    with agents.use(PLAYER):
        assert "time ran out" in turns.get(outcome.turn_id)["output_text"]


async def test_the_model_never_plays_the_users_villager(world, settings):
    _join(settings)
    assert (await pipeline.run_turn(PLAYER, "regular", 0)).status == "skipped"
    assert not [s for s, _ in world.seen if s == PLAYER]


async def test_a_villager_who_speaks_to_the_user_gets_a_live_reply(world, settings):
    _join(settings)
    bodies.update(PLAYER, place="cafe")
    bodies.update("tilly", place="cafe")
    world.script["tilly"] = [
        [call("say_to", villager="Ada", text="Hello, stranger.")],
        [call("end_turn", mood="curious", intention="serve")],
    ]
    round_task = asyncio.create_task(scheduler._turn_with_reactions("tilly", 0))
    for _ in range(300):
        turn = get_turn_manager().player_turn()
        if turn is not None:
            break
        await asyncio.sleep(0.01)
    assert turn["kind"] == "reaction"
    assert any("Hello, stranger." in text for text in turn["trigger"])
    await get_turn_manager().player_act("say_to", {"villager": "Tilly", "text": "Hello!"})
    get_turn_manager().player_end()
    outcomes = await asyncio.wait_for(round_task, 5)
    assert any(o.slug == PLAYER and o.kind == "reaction" for o in outcomes)


async def test_leaving_takes_the_user_off_the_island_until_they_join_again(world, settings):
    _join(settings)
    get_runtime_manager().leave_player()
    body = bodies.get(PLAYER)
    assert body.status == "away"
    assert PLAYER not in [b.slug for b in bodies.at_place(body.place)]
    assert PLAYER not in scheduler.order(0, bodies.all_bodies())
    fullness = body.fullness
    get_needs_manager().tick_all(30)
    assert bodies.get(PLAYER).fullness == fullness
    _join(settings)
    assert bodies.get(PLAYER).status == "awake"


async def test_a_refused_action_of_the_user_costs_no_action(world, settings):
    _join(settings)
    task = await _start()
    result = await get_turn_manager().player_act("say_to", {"villager": "Tilly", "text": "Hi?"})
    assert "not here" in result
    assert get_turn_manager().player_turn()["actions_left"] == 10
    get_turn_manager().player_end()
    await asyncio.wait_for(task, 2)
