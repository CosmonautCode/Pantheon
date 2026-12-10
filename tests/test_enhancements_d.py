"""Plan 14 batch D: the mayor's desk (E6), council (E12), budget (E13), elections and the
regime (E16)."""

from __future__ import annotations

from app.foundation.database_service.repositories import bodies, events, town, world_state
from app.sim.turn_service import get_turn_manager
from app.sim.turn_service.functions import extras
from app.world.economy_service import get_economy_manager
from app.world.governance_service import get_governance_manager
from app.world.governance_service.functions import council, elections, regime
from tests.fakes import call

END = [call("end_turn", mood="fine", intention="carry on")]
H18 = 12  # day 1, 18:00


async def _turn(world, slug: str, *steps, round_no: int = 4) -> None:
    world.script[slug] = [*[[s] for s in steps], END]
    await get_turn_manager().run_turn(slug, "regular", round_no)


def test_the_governors_desk_shows_the_real_treasury_and_its_runway(world):
    town.set_office("mayor", "cyrus", 0)
    world_state.set_value("treasury", 120)
    desk = [line for line in extras.todo("cyrus") if line.startswith("GOVERNOR'S DESK")]
    assert desk and "€120" in desk[0]
    assert not any(line.startswith("GOVERNOR'S DESK") for line in extras.todo("rex"))


async def test_the_clerk_reports_a_governor_who_did_nothing(world):
    town.set_office("mayor", "cyrus", 0)
    await get_governance_manager().on_round(H18)
    report = [e for e in events.latest(30) if e["kind"] == "mayor_report"]
    assert report and "took no action" in report[-1]["text"]


async def test_one_councillor_yes_passes_spending_beyond_the_solo_limit(world):
    town.set_office("mayor", "cyrus", 0)
    world_state.set_value("treasury", 200)
    bodies.update("cyrus", place="town_hall")
    await _turn(world, "cyrus", call("appoint_councillor", villager="Hugo"),
                call("appoint_councillor", villager="Agnes"),
                call("propose_to_council", action="spend", amount=60, reason="Clinic stock",
                     villager="Mira"))  # fmt: skip
    assert council.members() == ["hugo", "agnes"]
    before = bodies.get("mira").credits
    await _turn(world, "hugo", call("council_vote", item_id=1, choice="yes"))
    assert bodies.get("mira").credits == before + 60
    assert get_economy_manager().treasury() == 140


async def test_a_budget_caps_aid_while_a_council_sits(world):
    town.set_office("mayor", "cyrus", 0)
    world_state.set_value("treasury", 200)
    await _turn(world, "cyrus", call("appoint_councillor", villager="Hugo"),
                call("propose_to_council", action="budget", amount=10, reason="lean week",
                     repairs=0))  # fmt: skip
    await _turn(world, "hugo", call("council_vote", item_id=1, choice="yes"))
    await _turn(world, "cyrus", call("spend_treasury", villager="Moba", amount=15, reason="aid"))
    assert get_economy_manager().treasury() == 200  # refused: over the €10 aid cap


async def test_an_election_opens_when_the_term_ends_and_the_most_votes_win(world):
    town.set_office("mayor", "cyrus", 0)
    world_state.set_value("term_start", 0)
    start = 24 * 7 + 3  # day 8, 09:00: the Government Hall is open
    await get_governance_manager().on_round(start)
    assert elections.current()
    for slug in ("hugo", "cyrus"):
        bodies.update(slug, place="town_hall")
        await _turn(world, slug, call("stand_for_governor", pitch="I will do better"),
                    round_no=start + 1)  # fmt: skip
    for voter in ("mira", "rex"):
        bodies.update(voter, place="town_hall")
        await _turn(world, voter, call("vote_for_governor", candidate="Hugo"), round_no=start + 2)
    await get_governance_manager().on_round(start + 24)
    assert town.holder("mayor") == "hugo"


async def test_a_dictatorship_stops_elections_until_a_petition_restores_democracy(world):
    town.set_office("mayor", "cyrus", 0)
    await _turn(world, "cyrus", call("declare_dictatorship", reason="order"))
    assert regime.get() == "dictatorship"
    world_state.set_value("term_start", 0)
    await get_governance_manager().on_round(24 * 7)
    assert elections.current() is None  # no election under a dictator
    signers = [
        "mira",
        "jonas",
        "odette",
        "rex",
        "tilly",
        "silas",
        "kodi",
        "bram",
        "moba",
        "nell",
    ]  # more than half of 17
    for slug in signers:
        bodies.update(slug, place="square")
        await _turn(world, slug, call("sign_petition"), round_no=24 * 7 + 1)
    assert regime.get() == "democracy" and elections.current()
