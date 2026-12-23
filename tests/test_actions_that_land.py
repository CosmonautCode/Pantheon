"""Plan 39, feature 2: a villager's actions land. They walk to whom they talk to, a long walk or a
shift carries over the hour, a finished turn stops asking, and a turn's full text is kept."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from app.agent.tool_service import get_tool_manager
from app.foundation.common_service import agents, village_time
from app.foundation.common_service.models.tools import TurnRun
from app.foundation.database_service.functions import agent_db
from app.foundation.database_service.repositories import (
    bodies,
    events,
    relationships,
    turns,
    world_state,
)
from app.sim.turn_service.functions import budgets, pipeline, view
from app.world.map_service import get_map_manager
from app.world.work_service.functions import blocks
from scripts import run_report
from tests.fakes import call

TEN = 4  # the round of 10:00 on day one (the clock starts at 06:00)


def _run(slug: str, *, minutes: int = 60, round_no: int = TEN, kind: str = "regular") -> TurnRun:
    with agents.use(slug):
        turn_id = turns.start(round_no, kind)
    return TurnRun(slug=slug, round=round_no, turn_id=turn_id, kind=kind, calls_left=10,
                   minutes_left=minutes, place=bodies.get(slug).place)  # fmt: skip


async def _act(run: TurnRun, name: str, **args: object) -> str:
    tools = get_tool_manager()
    with agents.use(run.slug):
        defn = {d.name: d for d in tools.defs_for(view.gates(run))}[name]
        return await tools.invoke(defn, SimpleNamespace(deps=run), args)


def _refused(run: TurnRun) -> list[bool]:
    with agents.use(run.slug):
        return [bool(c["refused"]) for c in turns.calls_of(run.turn_id)]


def _saw(viewer: str, other: str, place: str) -> None:
    with agents.use(viewer):
        relationships.update(other, last_seen_place=place, last_seen_round=TEN - 1)


async def test_talking_to_someone_seen_elsewhere_walks_there_first(world):
    bodies.update("tilly", place="market")
    bodies.update("jonas", place="cafe")
    _saw("jonas", "tilly", "market")
    run = _run("jonas")
    result = await _act(run, "say_to", villager="Tilly", text="Good morning!")
    assert bodies.get("jonas").place == run.place == "market"
    assert "You walk to" in result and "You said it to Tilly" in result
    assert [e["kind"] for e in events.latest(2)] == ["moved", "said"]
    assert _refused(run) == [False]


async def test_nobody_is_found_by_magic(world):
    bodies.update("tilly", place="market")
    bodies.update("jonas", place="cafe")
    _saw("jonas", "tilly", "library")  # she has moved on since
    run = _run("jonas")
    result = await _act(run, "say_to", villager="Tilly", text="Good morning!")
    assert bodies.get("jonas").place == "cafe" and _refused(run) == [True]
    assert "Library" in result and "Market" not in result


async def test_a_walk_too_long_for_the_hour_arrives_next_hour_and_takes_its_time(world):
    bodies.update("jonas", place="cafe")
    minutes = get_map_manager().walk_minutes("cafe", "port")
    run = _run("jonas", minutes=minutes - 3)
    assert "set off" in await _act(run, "go_to", place="port")
    assert bodies.get("jonas").place == "cafe" and _refused(run) == [False]
    await get_map_manager().on_round(TEN + 1)
    assert bodies.get("jonas").place == "port"
    assert budgets.for_turn("regular", "jonas", TEN + 1)[1] == 60 - 3
    assert budgets.for_turn("regular", "jonas", TEN + 2)[1] == 60


async def test_a_walker_who_fell_asleep_does_not_arrive(world):
    bodies.update("jonas", place="cafe")
    run = _run("jonas", minutes=1)
    await _act(run, "go_to", place="port")
    bodies.update("jonas", status="asleep")
    await get_map_manager().on_round(TEN + 1)
    assert bodies.get("jonas").place == "cafe"


async def test_going_where_you_are_is_not_a_mistake(world):
    run = _run("jonas")
    result = await _act(run, "go_to", place=run.place)
    assert "already at" in result and _refused(run) == [False] and run.calls_left == 10


async def test_a_shift_that_does_not_fit_starts_next_hour(world):
    bodies.update("jonas", place="farm")
    assert village_time.hour_of(TEN) == 10
    run = _run("jonas", minutes=20)
    assert "11:00" in await _act(run, "start_shift", hours=1)
    assert _refused(run) == [False]
    assert not [e for e in events.latest(20) if e["kind"] == "worked"]
    assert blocks.on_round(TEN + 1) == ["jonas"]
    assert [e["actor"] for e in events.latest(20) if e["kind"] == "worked"] == ["jonas"]


async def test_after_one_call_too_many_only_the_end_is_offered_and_ending_is_never_refused(world):
    bodies.update("jonas", place=bodies.get("jonas").home_place, energy=10)
    world_state.set_value("round", 23)
    world.script["jonas"] = [
        [call("sleep")],
        [call("look_around")],
        [call("end_turn", mood="worn out", intention="sleep until morning")],
    ]
    outcome = await pipeline.run_turn("jonas", "regular", 23)
    offered = [{t.name for t in info.function_tools} for slug, info in world.seen
               if slug == "jonas"]  # fmt: skip
    assert "go_to" in offered[1] and offered[2] == {"end_turn"}
    with agents.use("jonas"):
        assert [c["refused"] for c in turns.calls_of(outcome.turn_id)] == [0, 1, 0]
        assert turns.get(outcome.turn_id)["mood"] == "worn out"


async def test_each_result_says_what_is_left_of_the_turn(world):
    world.script["jonas"] = [
        [call("look_around")],
        [call("end_turn", mood="calm", intention="work")],
    ]
    outcome = await pipeline.run_turn("jonas", "regular", TEN)
    with agents.use("jonas"):
        messages = turns.history(1)[0]
    assert outcome.status == "done"
    assert "9 actions and 60 minutes left" in messages


def test_a_turns_full_text_is_packed_and_comes_back_word_for_word(world):
    text = "The whole prompt, with every word. \u20ac5 \u2014 " * 200
    with agents.use("jonas"):
        turn_id = turns.start(TEN, "regular")
        turns.finish(turn_id, status="done", instructions=text, history_json=text, layers="[]")
        assert turns.get(turn_id)["instructions"] == text and turns.history(1) == [text]
        with agent_db.connect() as conn:
            stored = conn.execute("SELECT instructions FROM turns WHERE id = ?", (turn_id,))
            assert len(stored.fetchone()[0]) < len(text) / 10
        with agent_db.write() as conn:  # a turn from an older save is plain text
            conn.execute("UPDATE turns SET history_json = ? WHERE id = ?", (text, turn_id))
        assert turns.history(1) == [text]


async def test_the_run_report_counts_refusals_and_leaves_the_save_alone(world, settings):
    run = _run("jonas")
    await _act(run, "say_to", villager="Nobody", text="Hello?")
    found = run_report.report(settings.DATA_DIR)
    assert found["refused"] == 1 and found["calls"] >= 1
    assert "Refused: 1" in run_report.show(found)
    assert run_report.reason_of("Rosa is not here. You last saw them at the Market.") == (
        "the person is not here"
    )


@pytest.mark.parametrize("kind", ["reaction", "conversation"])
async def test_a_short_turn_never_walks_off_to_find_someone(world, kind):
    bodies.update("tilly", place="market")
    bodies.update("jonas", place="cafe")
    _saw("jonas", "tilly", "market")
    run = _run("jonas", minutes=10, kind=kind)
    await _act(run, "say_to", villager="Tilly", text="Hello!")
    assert bodies.get("jonas").place == "cafe" and _refused(run) == [True]
