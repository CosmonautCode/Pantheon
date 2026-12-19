"""The day-3 run review: an empty governor's seat opens an election each morning; a seat is its
own proposal kind; a place tool stops working once the villager walks away; resigning a job
needs a reason."""

from __future__ import annotations

from app.foundation.common_service import agents
from app.foundation.database_service.repositories import bodies, town, turns, world_state
from app.foundation.database_service.repositories import jobs as register
from app.sim.turn_service import get_turn_manager
from app.world.governance_service import get_governance_manager
from app.world.governance_service.functions import council, elections, laws, regime
from tests.fakes import call

END = [call("end_turn", mood="fine", intention="carry on")]
EIGHT, TEN = 2, 4  # 08:00 and 10:00 on day one


async def _act(world, slug: str, *parts, round_no: int = TEN) -> list[dict]:
    world.script[slug] = [[p] for p in parts] + [END]
    outcome = await get_turn_manager().run_turn(slug, "regular", round_no)
    with agents.use(slug):
        return turns.calls_of(outcome.turn_id)


async def test_an_empty_seat_opens_an_election_at_eight_under_democracy(world):
    assert town.holder("mayor") is None
    await get_governance_manager().on_round(EIGHT - 1)
    assert elections.current() is None  # only at 08:00
    await get_governance_manager().on_round(EIGHT)
    found = elections.current()
    assert found and found["why"] == "there is no governor"


async def test_no_empty_seat_election_with_a_governor_or_outside_democracy(world):
    town.set_office("mayor", "cyrus", 0)
    await get_governance_manager().on_round(EIGHT)
    assert elections.current() is None
    town.set_office("mayor", None, 0)
    regime.set_regime("emergency rule")
    await get_governance_manager().on_round(EIGHT + 24)
    assert elections.current() is None


async def test_a_candidate_who_stands_in_the_morning_election_becomes_governor(world):
    await get_governance_manager().on_round(EIGHT)
    bodies.update("bram", place="town_hall")
    calls = await _act(world, "bram", call("stand_for_governor", pitch="The truth, always"),
                       round_no=EIGHT + 1)  # fmt: skip
    assert not calls[0]["refused"], calls[0]["result"]
    await get_governance_manager().on_round(EIGHT + 24)
    assert town.holder("mayor") == "bram"


async def test_a_governor_proposal_with_no_villager_names_the_proposer(world):
    bodies.update("bram", place="town_hall")
    calls = await _act(world, "bram", call("submit_proposal", kind="governor",
                                           text="Elect me governor."))  # fmt: skip
    assert not calls[0]["refused"], calls[0]["result"]
    proposal = town.proposals(limit=1)[0]
    assert proposal["kind"] == "office"
    assert proposal["details"] == {"office": "mayor", "villager": "bram"}


async def test_an_office_proposal_without_its_seat_reads_the_seat_from_the_text(world):
    bodies.update("bram", place="town_hall")
    text = "I, Bram Holt, ask to be elected governor of the Lemonos Republic."
    calls = await _act(world, "bram", call("submit_proposal", kind="office", text=text,
                                           villager="Bram Holt"))  # fmt: skip
    assert not calls[0]["refused"], calls[0]["result"]
    assert town.proposals(limit=1)[0]["details"]["office"] == "mayor"


async def test_a_passed_councillor_proposal_seats_the_villager_on_the_council(world):
    bodies.update("odette", place="town_hall")
    await _act(world, "odette", call("submit_proposal", kind="councillor", villager="Mira",
                                     text="Mira for the council."))  # fmt: skip
    proposal = town.proposals(limit=1)[0]
    assert proposal["details"]["office"] == "councillor"
    for voter in ("rex", "tilly", "silas"):
        town.cast_vote(proposal["id"], voter, "yes")
    await get_governance_manager().on_round(proposal["closes_round"])
    assert "mira" in council.members()
    assert "councillor" not in town.offices()


async def test_a_councillor_proposal_is_refused_when_the_council_is_full(world):
    council.seat(["mira", "rex"])
    bodies.update("odette", place="town_hall")
    calls = await _act(world, "odette", call("submit_proposal", kind="councillor",
                                             villager="Nell", text="Nell too."))  # fmt: skip
    assert calls[0]["refused"] and "full" in calls[0]["result"]


async def test_a_place_tool_is_no_longer_offered_after_walking_away_from_the_place(world):
    bodies.update("nell", place="cafe", credits=20)
    calls = await _act(world, "nell", call("go_to", place="the Market"), call("buy_meal"))
    assert not calls[0]["refused"], calls[0]["result"]
    offered = [{t.name for t in info.function_tools} for s, info in world.seen if s == "nell"]
    assert "buy_meal" in offered[0] and "buy_meal" not in offered[1]
    assert not any(c["name"] == "buy_meal" and not c["refused"] for c in calls)
    assert bodies.get("nell").credits == 20


async def test_resigning_a_job_needs_a_reason_and_keeps_the_job_without_one(world):
    calls = await _act(world, "hugo", call("resign_job", reason=""))
    assert calls[0]["refused"] and "do not resign" in calls[0]["result"]
    assert register.keeper_of("bank") == "hugo"
    calls = await _act(world, "hugo", call("resign_job", reason="I want to farm instead"))
    assert not calls[0]["refused"] and register.keeper_of("bank") is None
    assert world_state.get("jobs_vacant")


def test_an_older_ban_on_quit_job_now_bans_resign_job(world):
    town.add_law(1, "ban", "Nobody quits.", {"tool": "quit_job", "villager": "everyone"}, 0)
    assert "resign_job" in laws.banned("hugo")
