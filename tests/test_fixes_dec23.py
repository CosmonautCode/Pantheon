"""The user's reports of 2026-12-23: requests to the ruler where votes are suspended, one grant a
day for each villager, paying into the Treasury, whispers that cannot fill a turn, and the night
work's true count."""

from __future__ import annotations

import pytest

from app.foundation.common_service import agents, village_time
from app.foundation.common_service.models.tools import Refused
from app.foundation.database_service.repositories import bodies, events, town
from app.sim.narrator_service.functions import night
from app.sim.turn_service import get_turn_manager
from app.sim.turn_service.functions import facts, view
from app.world.economy_service import get_economy_manager
from app.world.governance_service.functions import grants, regime, requests
from tests.fakes import call

END = [call("end_turn", mood="fine", intention="carry on")]


async def _turn(world, slug: str, step, round_no: int = 4) -> None:
    world.script[slug] = [[step], END]
    bodies.update(slug, place="town_hall")
    await get_turn_manager().run_turn(slug, "regular", round_no)


def _dictatorship() -> None:
    town.set_office("mayor", "cyrus", 0)
    regime.set_regime("dictatorship")


async def test_under_a_ruler_a_proposal_becomes_a_request_the_governor_grants(world):
    _dictatorship()
    await _turn(world, "mira", call("submit_proposal", kind="curfew", text="Nobody out at night.",
                                    details="from=22, to=5"))  # fmt: skip
    [asked] = requests.waiting()
    assert asked["author"] == "mira" and town.proposals("open") == []
    assert "REQUESTS TO YOU" in requests.todo("cyrus")[0] and requests.todo("mira") == []
    await _turn(world, "cyrus", call("grant_request", number=asked["id"]), round_no=5)
    assert town.get_proposal(asked["id"])["status"] == "passed" and town.laws_of("curfew")
    assert events.latest(5, kind="request_granted")


async def test_the_ruler_may_refuse_a_request_or_let_it_lapse(world):
    _dictatorship()
    for n in range(2):
        await _turn(world, "jonas", call("submit_proposal", kind="law", text=f"Law {n}."), 4 + n)
    first, second = requests.waiting()
    await _turn(world, "cyrus", call("refuse_request", number=first["id"], reason="No."), 6)
    assert town.get_proposal(first["id"])["status"] == "rejected"
    requests.lapse(second["closes_round"])
    assert town.get_proposal(second["id"])["status"] == "lapsed" and requests.waiting() == []


async def test_only_the_governor_answers_and_a_democracy_still_votes(world):
    _dictatorship()
    await _turn(world, "jonas", call("submit_proposal", kind="law", text="A law."))
    [asked] = requests.waiting()
    run = type("Run", (), {"slug": "mira", "round": 5})()
    with pytest.raises(Refused):
        requests._mine(run, asked["id"])
    regime.set_regime("democracy")
    await _turn(world, "jonas", call("submit_proposal", kind="law", text="Another law."), 6)
    assert len(town.proposals("open")) == 1


async def test_a_grant_to_the_same_villager_can_be_proposed_once_a_day(world):
    ask = call("submit_proposal", kind="fund", text="For the campaign.", villager="Cyrus",
               amount=450)  # fmt: skip
    await _turn(world, "waffles", ask)
    await _turn(world, "waffles", ask, round_no=6)
    assert len(town.proposals("open")) == 1
    with pytest.raises(Refused, match="once|today"):
        grants.check_once("cyrus", 7)
    grants.check_once("mira", 7)  # another villager may be granted money the same day
    grants.check_once("cyrus", village_time.round_at(2, 8))  # and Cyrus again the next day


async def test_a_villager_pays_their_own_money_into_the_treasury(world):
    economy = get_economy_manager()
    bodies.update("cyrus", credits=500)
    before, total = economy.treasury(), economy.money_supply()["total"]
    await _turn(world, "cyrus", call("pay_into_treasury", amount=300))
    assert economy.treasury() == before + 300 and bodies.get("cyrus").credits == 200
    assert economy.money_supply()["total"] == total


def test_a_rich_governor_of_an_empty_treasury_is_told_to_pay_in(world):
    town.set_office("mayor", "cyrus", 0)
    bodies.update("cyrus", credits=1372)
    economy = get_economy_manager()
    economy.treasury_add(-economy.treasury() + 12)
    assert "pay_into_treasury" in grants.todo("cyrus")[0] and grants.todo("mira") == []
    with agents.use("cyrus"):
        assert "€1372 of your own (not the Treasury's)" in facts.facts(bodies.get("cyrus"))


def test_only_the_newest_whispers_reach_a_turn_and_none_is_long(world):
    many = [{"id": n, "round": 4, "kind": "overseer_thought", "place": None, "source": "overseer",
             "text": "A thought comes to you: " + "think of the sea " * 60} for n in range(9)]
    said = {"id": 99, "round": 4, "kind": "said", "place": None, "source": "mira", "text": "Hi."}
    lines = view.recently([*many, said])
    assert lines[0].startswith("(6 older thoughts")
    assert len(lines) == 1 + view.WHISPERS + 1 and lines[-1].endswith("Hi.")
    assert all(len(line) < view.WHISPER_CHARS + 40 for line in lines[1:])


async def test_the_night_work_counts_the_villagers_there_are(world, monkeypatch):
    shown = []
    monkeypatch.setattr(night.get_event_hub(), "publish", lambda *a, **k: shown.append(k["text"]))
    living = [b for b in bodies.all_bodies() if not b.is_dead]
    await night.night_due(village_time.round_at(2, night.NIGHT_HOUR))
    assert f"(1 of {len(living)})" in shown[0] and f"({len(living)} of {len(living)})" in shown[-1]
