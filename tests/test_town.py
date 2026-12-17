"""Phase 5: votes, laws that change gates, the Warden, detention, projects, the paper."""

from __future__ import annotations

from app.foundation.database_service.repositories import (
    bodies,
    events,
    items,
    justice,
    public,
    town,
)
from app.sim.narrator_service import get_narrator_manager
from app.sim.turn_service import get_turn_manager
from app.world.economy_service import get_economy_manager
from app.world.governance_service import get_governance_manager
from app.world.justice_service import get_justice_manager
from tests.fakes import call

END = [call("end_turn", mood="fine", intention="carry on")]


async def _propose(world, slug: str, **args) -> int:
    bodies.update(slug, place="town_hall")
    world.script[slug] = [[call("submit_proposal", **args)], END]
    await get_turn_manager().run_turn(slug, "regular", 2)
    return town.proposals("open")[0]["id"]


async def _votes(world, pid: int, choices: dict[str, str]) -> None:
    for slug, choice in choices.items():
        bodies.update(slug, place="town_hall")
        world.script[slug] = [[call("vote", proposal_id=pid, choice=choice)], END]
        await get_turn_manager().run_turn(slug, "regular", 3)


async def test_a_proposal_passes_at_seventy_percent_and_becomes_law(world):
    get_governance_manager().set_vote_rules(mandatory=False)  # settle early
    pid = await _propose(world, "cyrus", kind="close_place", text="The Market closes.",
                         place="market")  # fmt: skip
    await _votes(world, pid, {s: "yes" for s in ("mira", "jonas", "odette", "rex", "tilly")})
    assert get_governance_manager().settle(4) == []  # 8 of 15 needed
    await _votes(world, pid, {s: "yes" for s in ("kodi", "bram", "moba", "nell", "hugo", "agnes")})
    assert get_governance_manager().settle(4) == [pid]
    assert "market" in get_governance_manager().closed_places()
    bodies.update("silas", place="market")
    world.script["silas"] = [END]
    await get_turn_manager().run_turn("silas", "regular", 4)
    assert "buy_item" not in world.offered("silas")


async def test_a_proposal_fails_early_when_seventy_percent_is_out_of_reach(world):
    get_governance_manager().set_vote_rules(mandatory=False)  # settle early
    pid = await _propose(world, "silas", kind="fund", text="Pay Silas 50.", villager="Silas",
                         amount=50)  # fmt: skip
    await _votes(
        world,
        pid,
        {
            s: "no"
            for s in (
                "mira",
                "jonas",
                "odette",
                "rex",
                "bram",
                "tilly",
                "kodi",
                "moba",
                "nell",
                "hugo",
            )
        },  # 10 of 17: a yes majority is out of reach
    )
    assert get_governance_manager().settle(4) == [pid]
    assert town.get_proposal(pid)["status"] == "rejected"
    assert bodies.get("silas").credits == 20


async def test_a_banned_action_is_not_offered(world):
    get_governance_manager().set_vote_rules(mandatory=False)  # settle early
    pid = await _propose(world, "mira", kind="ban", text="Rex may not punch.", villager="Rex",
                         tool="punch")  # fmt: skip
    voters = (
        "jonas",
        "odette",
        "tilly",
        "silas",
        "kodi",
        "moba",
        "nell",
        "hugo",
        "agnes",
        "vince",
        "rosa",
    )
    await _votes(world, pid, {s: "yes" for s in voters})
    assert get_governance_manager().settle(4) == [pid]
    world.script["rex"] = [END]
    await get_turn_manager().run_turn("rex", "regular", 4)
    assert "punch" not in world.offered("rex") and "shove" in world.offered("rex")


async def test_the_warden_upholds_from_the_log_and_detention_removes_turns(world):
    for slug in ("silas", "bram"):
        bodies.update(slug, place="cafe")
    world.script["silas"] = [[call("punch", villager="Bram")], END]
    await get_turn_manager().run_turn("silas", "regular", 2)
    assert bodies.get("bram").health == 88
    bodies.update("bram", place="watch_house")
    world.script["bram"] = [
        [call("file_complaint", villager="Silas", what="he punched me")],
        [call("file_complaint", villager="Moba", what="she looked at me")],
        END,
    ]
    await get_turn_manager().run_turn("bram", "regular", 3)
    for case in justice.complaints("reported"):
        justice.set_status(case["id"], "open")  # doc 35: both arrested; now the Warden rules
    await get_justice_manager().on_round(4)
    rulings = [e["text"] for e in events.latest(20) if e["kind"] == "ruling"]
    assert any("Upheld" in r and "detained for 6 hours" in r for r in rulings)
    assert any("Dismissed" in r for r in rulings)
    assert bodies.get("silas").status == "detained" and bodies.get("silas").credits == 0
    assert get_economy_manager().upkeep_debts()["silas"]["owed"] == 5  # €20 fine + €5 damages
    outcomes = await get_turn_manager().run_round()
    assert all(o.slug != "silas" for o in outcomes)


async def test_a_project_completes_when_the_parts_are_in(world):
    bodies.update("kodi", place="square")
    for _ in range(5):
        items.add("parts", "kodi")
    world.script["kodi"] = [
        [call("start_project", name="The Well", goal="clean water", parts_needed=5)],
        [call("contribute", project_id=1, parts=5)],
        END,
    ]
    await get_turn_manager().run_turn("kodi", "regular", 2)
    assert public.get_project(1)["status"] == "done"
    assert any(e["kind"] == "project_done" for e in events.latest(10))


async def test_the_printer_sets_a_paper_at_seven(world):
    world.text = "VILLAGE BUILDS A WELL. Everyone helped."
    events.append(20, "project_done", actor="kodi", text='The village finished "The Well"!',
                  data={"reach": "village"})  # fmt: skip
    await get_narrator_manager().on_round(25)  # day 2, 07:00
    assert public.newspaper(2)["text"].startswith("VILLAGE BUILDS A WELL")


async def test_a_majority_of_votes_cast_decides_with_no_minimum_turnout(world):
    gov = get_governance_manager()
    assert gov.vote_rules()["open_hours"] == 24 and gov.vote_rules()["pass_share"] == 0.5
    pid = await _propose(world, "cyrus", kind="close_place", text="The Park closes.",
                         place="park")  # fmt: skip
    proposal = town.get_proposal(pid)
    assert proposal["closes_round"] - proposal["opened_round"] == 24
    bodies.update("rosa", place="port")
    world.script["rosa"] = [[call("vote", proposal_id=pid, choice="no")], END]
    await get_turn_manager().run_turn("rosa", "regular", 4)
    assert "rosa" not in town.votes_on(pid)  # votes are cast at the Government Hall only
    assert gov.settle(proposal["closes_round"] - 1) == []  # still open
    assert gov.settle(proposal["closes_round"]) == [pid]  # 1 yes, 0 no: passes
    assert town.get_proposal(pid)["status"] == "passed"


async def test_voting_is_compulsory_and_absent_voters_are_fined(world):
    gov = get_governance_manager()
    assert gov.vote_rules()["mandatory"]
    pid = await _propose(world, "cyrus", kind="close_place", text="The Park closes.",
                         place="park")  # fmt: skip
    proposal = town.get_proposal(pid)
    for slug in ("mira", "jonas", "odette", "rex", "tilly", "silas", "kodi", "bram"):
        town.cast_vote(pid, slug, "yes")
    assert gov.settle(4) == []  # a majority, but not everyone has voted yet
    bodies.update("moba", credits=10)
    assert gov.settle(proposal["closes_round"]) == [pid]
    assert bodies.get("moba").credits == 8  # €2 for not voting
