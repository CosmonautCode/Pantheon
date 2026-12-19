"""Plan 39, feature 6: the Clerk names real problems and the village answers with laws; candidates
make promises the game checks; and when nobody answers, people protest, strike and rise."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from app.foundation.common_service import agents, village_time
from app.foundation.common_service.models.tools import Refused, TurnRun
from app.foundation.common_service.text_budget import estimate_tokens
from app.foundation.database_service.repositories import (
    bodies,
    events,
    jobs,
    public,
    relationships,
    town,
    world_state,
)
from app.world.gathering_service import get_gathering_manager
from app.world.governance_service import get_governance_manager
from app.world.governance_service.functions import (
    campaign,
    elections,
    issues,
    nation,
    promises,
    regime,
    unrest,
)
from app.world.village_service import get_village_manager

NINE = village_time.round_at(2, 9)


def _ctx(slug: str, round_no: int = NINE) -> SimpleNamespace:
    run = TurnRun(slug=slug, round=round_no, turn_id=1, kind="regular", calls_left=9,
                  minutes_left=60, place="town_hall")  # fmt: skip
    return SimpleNamespace(deps=run)


def _hungry(count: int) -> list[str]:
    everyone = sorted(b.slug for b in bodies.living())
    for n, slug in enumerate(everyone):
        bodies.update(slug, fullness=10 if n < count else 90, status="awake")
    return everyone[:count]


def _feel(other: str, **feelings: int) -> None:
    for slug, value in feelings.items():
        with agents.use(slug):
            relationships.ensure(other)
            relationships.update(other, feeling=value)


def test_hunger_is_named_as_an_issue_with_answers_that_are_laws(world):
    hurt = _hungry(8)
    issues.on_round(NINE)
    found = issues.current()
    assert found["key"] == "hunger" and found["hurt"] == hurt
    assert [a["kind"] for a in found["answers"]] == ["basic_income", "price_cap"]
    told = events.latest(1)[0]
    assert told["kind"] == "issue_named" and "8 villagers are hungry" in told["text"]


def test_a_village_without_trouble_gets_no_issue(world):
    _hungry(0)
    issues.on_round(NINE)
    assert issues.current() is None


async def test_three_backers_put_an_answer_to_the_vote(world):
    _hungry(8)
    issues.on_round(NINE)
    for slug in ("rosa", "hugo", "nell"):
        assert "issue" in issues.flags(_ctx(slug).deps)
        await issues.back_answer(_ctx(slug), 1)
    assert "issue" not in issues.flags(_ctx("rosa").deps)
    proposal = town.proposals("open")[0]
    assert (proposal["kind"], proposal["author"]) == ("basic_income", "rosa")
    assert proposal["details"] == {"amount": 2}
    with pytest.raises(Refused):
        await issues.back_answer(_ctx("silas"), 2)


async def test_one_backer_is_enough_after_half_a_day(world):
    _hungry(8)
    issues.on_round(NINE)
    await issues.back_answer(_ctx("rosa"), 2)
    issues.on_round(NINE + 11)
    assert town.proposals("open") == []
    issues.on_round(NINE + 12)
    assert town.proposals("open")[0]["kind"] == "price_cap"


def test_an_issue_closes_when_things_are_better_and_another_waits_a_day(world):
    _hungry(8)
    issues.on_round(NINE)
    _hungry(0)
    issues.on_round(NINE + 6)
    assert issues.current() is None
    _hungry(8)
    issues.on_round(NINE + 23)
    assert issues.current() is None
    issues.on_round(NINE + 48)
    assert issues.current()["key"] == "hunger"


def test_what_an_issue_adds_to_a_turn_is_short(world):
    hurt = _hungry(8)
    issues.on_round(NINE)
    assert estimate_tokens(" ".join(issues.todo(hurt[0]))) <= 80
    assert issues.todo("waffles") == []


# ---- promises --------------------------------------------------------------------------------
@pytest.mark.parametrize(("text", "kinds"), [
    ("tax 8; no curfew", ["tax", "no_curfew"]),
    ("We will build a radio station and lower the tax to 6%.", ["build", "tax"]),
    ("income 2, no decree", ["income", "no_decree"]),
    ("I will make everyone happy", []),
])  # fmt: skip
def test_only_what_the_game_can_check_counts_as_a_promise(world, text, kinds):
    assert [p["kind"] for p in promises.parse(text)] == kinds


async def _elected(slug: str, vows: str) -> int:
    elections.open_election(NINE, "a test")
    await elections.stand_for_governor(_ctx(slug), "Trust me", vows)
    closes = elections.current()["closes"]
    elections.on_round(closes, "democracy")
    assert town.holder("mayor") == slug
    return closes


async def test_a_broken_promise_is_told_at_once_and_only_once(world):
    start = await _elected("cyrus", "no curfew")
    town.add_law(None, "curfew", "Nobody out.", {"from": 22, "to": 5}, start)
    for n in range(1, 4):
        elections.on_round(start + n, "democracy")
    told = events.latest(50, kind="promise_broken")
    assert len(told) == 1 and "no curfew" in told[0]["text"] and told[0]["actor"] == "cyrus"


async def test_a_new_governor_has_a_day_to_bring_the_tax_down(world):
    nation.set_value("tax_rate", 20)
    start = await _elected("cyrus", "tax 8")
    elections.on_round(start + 5, "democracy")
    assert events.latest(50, kind="promise_broken") == []
    nation.set_value("tax_rate", 8)
    elections.on_round(start + 30, "democracy")
    assert events.latest(50, kind="promise_broken") == []


async def test_at_the_end_of_the_term_every_promise_is_counted(world):
    start = await _elected("cyrus", "income 2; no curfew")
    town.set_office("mayor", None, start + 10)
    elections.on_round(start + 10, "emergency rule")
    kept = [e["text"] for e in events.latest(50, kind="promise_kept")]
    broken = [e["text"] for e in events.latest(50, kind="promise_broken")]
    assert len(kept) == 1 and "no curfew" in kept[0]
    assert len(broken) == 1 and "€2 a day" in broken[0]


async def test_two_candidates_debate_and_the_paper_has_a_poll(world):
    elections.open_election(NINE, "a test")
    await elections.stand_for_governor(_ctx("cyrus"), "Plans", "tax 8")
    campaign.on_round(NINE + 1)
    assert public.events_planned() == [] and campaign.poll(NINE + 1) == ""
    await elections.stand_for_governor(_ctx("nell"), "Heart", "no curfew")
    _feel("nell", rosa=50, hugo=50, silas=50)
    for _ in range(2):
        campaign.on_round(NINE + 2)
    planned = public.events_planned()
    assert len(planned) == 1 and planned[0]["scene"] == "debate"
    assert campaign.poll(NINE + 3).startswith("ELECTION POLL: ")
    assert "[promises tax of 8% or less]" in elections.todo("rosa", NINE + 3)[0]


# ---- unrest ----------------------------------------------------------------------------------
def _ignored(hours: int) -> None:
    unrest.on_round(NINE + hours)


async def test_an_ignored_issue_leads_to_a_protest_and_then_a_strike(world):
    town.set_office("mayor", "cyrus", 0)
    _hungry(8)
    issues.on_round(NINE)
    _ignored(20)
    assert public.events_planned() == []
    _ignored(36)
    planned = public.events_planned()[0]
    assert planned["scene"] == "protest" and planned["title"] == "a protest about hunger"
    scene = get_gathering_manager().starting(planned["round"], set())[0]
    with agents.use(planned["leader"]):
        before = (relationships.get("cyrus") or {}).get("feeling") or 0
    bodies.update(planned["leader"], place="square", fullness=50)
    await get_gathering_manager().hold(scene, planned["round"])
    with agents.use(planned["leader"]):
        assert relationships.get("cyrus")["feeling"] < before
    _hungry(17)
    jobs.set_job("jonas", place="farm", post="keeper", round_no=0)
    issues._save({**issues.current(), "hurt": ["jonas", "rosa", "hugo"]})
    _ignored(60)
    assert "farm" in get_village_manager().closed_now()
    assert events.latest(1)[0]["kind"] == "strike"


@pytest.mark.parametrize(("angry", "loyal", "falls"), [(8, 1, True), (3, 8, False)])
def test_a_rising_is_decided_by_how_many_stand_on_each_side(world, angry, loyal, falls):
    town.set_office("mayor", "cyrus", 0)
    regime.set_regime("dictatorship")
    _hungry(9)
    issues.on_round(NINE)
    people = [b.slug for b in bodies.living() if b.slug not in ("cyrus", "rex")]
    _feel("cyrus", **dict.fromkeys(people[:angry], -60),
          **dict.fromkeys(people[angry:angry + loyal], 60))  # fmt: skip
    issues.set_stage(2)
    _ignored(84)
    event = events.latest(1, kind="coup")[0]
    assert event["data"]["won"] is falls
    assert (regime.get() == "democracy") is falls
    assert (bodies.get("cyrus").status == "detained") is falls


def test_under_a_democracy_nobody_rises_against_the_governor(world):
    town.set_office("mayor", "cyrus", 0)
    _hungry(9)
    issues.on_round(NINE)
    issues.set_stage(2)
    _ignored(84)
    assert events.latest(5, kind="coup") == []


def test_the_government_page_knows_the_issue(world):
    _hungry(8)
    issues.on_round(NINE)
    world_state.set_value("round", NINE)
    assert get_governance_manager().politics(NINE)["issue"]["key"] == "hunger"
