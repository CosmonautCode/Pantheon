"""One villager, one seat (the user's rule of 2026-12-18): the governor cannot appoint a seat
holder, a villager who wins a seat by vote leaves the old one, and a save where one villager holds
several seats keeps the highest."""

from __future__ import annotations

from app.foundation.common_service import agents
from app.foundation.database_service.repositories import bodies, events, town, turns
from app.sim.turn_service import get_turn_manager
from app.world.governance_service import get_governance_manager
from app.world.governance_service.functions import council, laws, seats
from tests.fakes import call

END = [call("end_turn", mood="fine", intention="carry on")]


async def _act(world, slug: str, *parts) -> list[dict]:
    world.script[slug] = [[p] for p in parts] + [END]
    outcome = await get_turn_manager().run_turn(slug, "regular", 4)
    with agents.use(slug):
        return turns.calls_of(outcome.turn_id)


async def test_the_governor_cannot_appoint_themself_or_another_seat_holder(world):
    town.set_office("constable", None, 0)  # Rex starts as constable
    town.set_office("mayor", "rex", 0)
    council.seat(["mira"])
    bodies.update("rex", place="town_hall")
    calls = await _act(world, "rex", call("appoint", office="constable", villager="Rex"),
                       call("appoint", office="treasurer", villager="Mira"),
                       call("appoint_councillor", villager="Rex"))  # fmt: skip
    assert [c["refused"] for c in calls[:3]] == [1, 1, 1], [c["result"] for c in calls]
    assert town.holder("constable") is None and council.members() == ["mira"]


def test_a_villager_voted_into_a_seat_leaves_the_seat_they_held(world):
    town.set_office("constable", "rex", 0)
    text = laws._seat("mayor", "rex", 5)
    assert town.holder("mayor") == "rex" and town.holder("constable") is None
    assert "leaves the seat of constable" in text


async def test_a_save_with_several_seats_keeps_the_highest_and_the_clerk_says_so(world):
    town.set_office("mayor", "rex", 0)
    town.set_office("constable", "rex", 0)
    council.seat(["rex", "mira"])
    await get_governance_manager().on_round(7)
    assert seats.held_by("rex") == ["mayor"]
    assert council.members() == ["mira"]
    notes = [e["text"] for e in events.latest(20, kind="seat_vacated")]
    assert len(notes) == 2 and all("Rex Calder is governor" in n for n in notes)
