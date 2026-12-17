"""Doc 34 sections 1 and 2: the Overseer sees who voted for what; a villager knows its own vote."""

from __future__ import annotations

import json

from app.foundation.common_service import agents
from app.foundation.database_service.repositories import bodies, events, town, turns, world_state
from app.insight.inspect_service.functions import agent_view
from app.sim.turn_service import get_turn_manager
from app.world.governance_service import get_governance_manager
from app.world.governance_service.functions import clerk
from tests.fakes import call

END = [call("end_turn", mood="fine", intention="carry on")]


async def _act(world, slug: str, *parts, round_no: int = 3) -> list[dict]:
    bodies.update(slug, place="town_hall")
    world.script[slug] = [list(parts), END]
    outcome = await get_turn_manager().run_turn(slug, "regular", round_no)
    with agents.use(slug):
        return turns.calls_of(outcome.turn_id)


async def _proposal(world) -> int:
    await _act(world, "cyrus", call("submit_proposal", kind="close_place",
                                    text="The Park closes.", place="park"), round_no=2)  # fmt: skip
    return town.proposals("open")[0]["id"]


async def test_a_second_vote_with_the_same_choice_is_refused_and_costs_no_action(world):
    pid = await _proposal(world)
    await _act(world, "mira", call("vote", proposal_id=pid, choice="no"))
    found = await _act(world, "mira", call("vote", proposal_id=pid, choice="no"))
    assert found[0]["refused"] == 1 and "already voted no" in found[0]["result"]
    assert town.votes_on(pid)["mira"] == "no"


async def test_a_villager_may_change_its_vote_before_the_close(world):
    pid = await _proposal(world)
    await _act(world, "mira", call("vote", proposal_id=pid, choice="no"))
    found = await _act(world, "mira", call("vote", proposal_id=pid, choice="yes"))
    assert "from no to yes" in found[0]["result"]
    assert town.votes_on(pid)["mira"] == "yes"


async def test_the_list_of_proposals_says_how_you_voted_and_not_how_others_did(world):
    pid = await _proposal(world)
    await _act(world, "mira", call("vote", proposal_id=pid, choice="no"))
    mine = await _act(world, "mira", call("list_proposals"))
    theirs = await _act(world, "jonas", call("list_proposals"))
    assert "you voted no" in mine[0]["result"]
    assert "you have not voted" in theirs[0]["result"]
    assert "Mira" not in theirs[0]["result"].replace("by Cyrus", "")


async def test_the_voted_event_keeps_the_choice_in_its_data_and_not_in_its_text(world):
    pid = await _proposal(world)
    await _act(world, "mira", call("vote", proposal_id=pid, choice="abstain"))
    voted = events.latest(5, kind="voted")[0]
    assert voted["data"]["choice"] == "abstain"
    assert "abstain" not in voted["text"]


async def test_a_villager_who_voted_on_everything_is_told_so(world):
    pid = await _proposal(world)
    assert clerk.my_votes("cyrus") == [
        f"Your votes: #{pid} yes. You have voted on every open proposal. You may change a vote "
        "before the close."
    ]
    assert clerk.my_votes("jonas") == []
    assert any(f"Your votes: #{pid} yes" in line for line in get_governance_manager().todo("cyrus"))


async def test_the_villager_panel_lists_its_votes_for_the_overseer(world):
    pid = await _proposal(world)
    assert agent_view.detail("cyrus")["votes"] == [{"proposal": pid, "choice": "yes"}]


async def test_the_town_view_lists_council_items_with_their_votes(world):
    items = [{"id": 1, "action": "tax", "details": {"amount": 15, "reason": "roads"},
              "votes": {"odette": "yes"}, "status": "passed"}]  # fmt: skip
    world_state.set_value("council_items", json.dumps(items))
    record = get_governance_manager().politics(0)["council_record"]
    assert record[0]["votes"] == {"odette": "yes"} and record[0]["status"] == "passed"
