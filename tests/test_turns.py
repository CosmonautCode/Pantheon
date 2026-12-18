"""Phase 2: one agent thinks. A fake-model turn moves, speaks and ends."""

from __future__ import annotations

from app.foundation.common_service import agents
from app.foundation.database_service.repositories import bodies, events, observations, turns
from app.foundation.database_service.repositories import events as log
from app.sim.turn_service import get_turn_manager
from app.sim.turn_service.functions import recall
from tests.fakes import call


async def test_a_turn_moves_speaks_and_ends_and_the_listener_reacts(world):
    bodies.update("tilly", place="cafe")
    world.script["mira"] = [
        [call("go_to", place="the cafe")],
        [call("say_to", villager="Tilly", text="Morning! Is the bread fresh?")],
        [call("end_turn", mood="hungry", intention="eat breakfast")],
    ]
    world.script["tilly"] = [
        [call("say_to", villager="Mira", text="Fresh this hour, love.")],
        [call("end_turn", mood="busy", intention="serve Mira")],
    ]
    outcomes = await get_turn_manager().run_round()
    mira = [o for o in outcomes if o.slug == "mira" and o.kind == "regular"][0]
    assert mira.status == "done"
    assert bodies.get("mira").place == "cafe"
    assert bodies.get("mira").intention == "eat breakfast"
    said = [e for e in events.latest(50) if e["kind"] == "said"]
    assert [e["actor"] for e in said[:2]] == ["mira", "tilly"]
    assert any(o.slug == "tilly" and o.kind == "reaction" for o in outcomes)
    with agents.use("mira"):
        heard = [o["text"] for o in observations.recent(10)]
        assert any("Fresh this hour" in text for text in heard)
        calls = turns.calls_of(mira.turn_id)
    assert [c["name"] for c in calls] == ["go_to", "say_to", "end_turn"]


async def test_tools_outside_the_place_are_not_offered(world):
    world.script["mira"] = [[call("end_turn", mood="calm", intention="stay home")]]
    await get_turn_manager().run_turn("mira", "regular", 0)
    offered = world.offered("mira")
    assert "sleep" in offered and "self_care" in offered
    assert "speak_to_all" not in offered


async def test_a_refused_call_is_recorded_and_costs_no_time(world):
    world.script["mira"] = [
        [call("say_to", villager="Jonas", text="hello?")],
        [call("end_turn", mood="lonely", intention="find Jonas")],
    ]
    outcome = await get_turn_manager().run_turn("mira", "regular", 0)
    with agents.use("mira"):
        first = turns.calls_of(outcome.turn_id)[0]
    assert first["refused"] == 1 and "not here" in first["result"]


async def test_the_budget_stops_a_turn_that_keeps_acting(world):
    world.script["mira"] = [[call("look_around")] for _ in range(20)]
    outcome = await get_turn_manager().run_turn("mira", "reaction", 0)
    with agents.use("mira"):
        recorded = turns.calls_of(outcome.turn_id)
    assert sum(1 for c in recorded if not c["refused"]) == 2  # a reaction has 2 actions
    assert any(c["refused"] for c in recorded)


async def test_a_turn_with_no_actions_left_can_still_end_and_keep_its_plan(world):
    world.script["mira"] = [
        [call("look_around")], [call("look_around")],
        [call("end_turn", mood="tired but fine", intention="go home")],
    ]  # fmt: skip
    outcome = await get_turn_manager().run_turn("mira", "reaction", 0)
    with agents.use("mira"):
        recorded = turns.calls_of(outcome.turn_id)
        turn = turns.get(outcome.turn_id)
    assert [c["refused"] for c in recorded] == [0, 0, 0]
    assert turn["mood"] == "tired but fine" and turn["intention"] == "go home"


async def test_the_layers_carry_place_people_and_unseen_observations(world):
    bodies.update("jonas", place="home_1")
    events.append(0, "said", actor="jonas", target="mira", place="home_1",
                  text='Jonas to Mira: "Need a hand?"')  # fmt: skip
    get_turn_manager().deliver()
    world.script["mira"] = [[call("end_turn", mood="ok", intention="answer Jonas")]]
    outcome = await get_turn_manager().run_turn("mira", "regular", 0)
    with agents.use("mira"):
        text = turns.get(outcome.turn_id)["instructions"]
        assert observations.unseen() == []
    assert "Jonas Pike, the farmer" in text
    assert "Need a hand?" in text
    assert "## Who is engaging you" in text and "You are at Mira's House" in text


async def test_each_turn_recalls_todays_boat_and_what_you_already_said(world):
    log.append(2, "boat_docked", actor="boat", place="port", text="docked",
               data={"reach": "village", "cargo": {"fish": 5}})  # fmt: skip
    log.append(3, "asked", actor="tilly", place="cafe", text="Tilly asked",
               data={"line": "What came off the boat?"})  # fmt: skip
    assert "unloaded 5 fish" in recall.today(4)
    assert "What came off the boat?" in recall.already_said("tilly", 4)
    assert recall.already_said("mira", 4) is None


async def test_a_refused_call_gives_its_action_back_up_to_the_cap(world):
    # Jonas is not at Mira's house: each say_to is refused. Five give their action back, the
    # sixth costs one. A reaction turn has 2 actions (end_turn is free), so one look_around
    # still fits and the second is refused.
    world.script["mira"] = [
        *[[call("say_to", villager="Jonas", text="hello?")] for _ in range(6)],
        [call("look_around")],
        [call("look_around")],
    ]
    outcome = await get_turn_manager().run_turn("mira", "reaction", 0)
    with agents.use("mira"):
        recorded = turns.calls_of(outcome.turn_id)
    assert sum(1 for c in recorded if c["refused"]) == 7
    assert [c["name"] for c in recorded if not c["refused"]] == ["look_around"]
