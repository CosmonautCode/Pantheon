"""Plan 39, feature 13: Malden (once Kastri), the neighbouring island, is a model of rules. Its
letters, treaties and tariffs change what our boat trade costs, and a vote here can break a treaty
there."""

from __future__ import annotations

from random import Random

import pytest

from app.fleet.runtime_service import get_runtime_manager
from app.fleet.runtime_service.functions import migrants, simulations
from app.foundation.common_service import village_time
from app.foundation.common_service.models.tools import Refused
from app.foundation.database_service.repositories import bodies, events, town, world_state
from app.foundation.sim_settings_service import get_sim_settings_manager
from app.sim.turn_service import get_turn_manager
from app.world.economy_service import get_economy_manager
from app.world.governance_service import get_governance_manager
from app.world.item_service import get_item_manager
from app.world.neighbour_service import get_neighbour_manager
from app.world.neighbour_service.functions import days, letters, model, state, treaties
from tests.fakes import call


def _other(**changes: object) -> dict:
    """The neighbour with these figures, kind unless told otherwise."""
    found = {**state.load(), "trouble": None, "food": 20, "money": 1000, "regard": 0,
             "governor": {"name": "Ione Marsh", "character": "kind"}, **changes}  # fmt: skip
    state.save(found)
    return found


def _letter(kind: str, **changes: object) -> dict:
    return _other(letter={"kind": kind, "text": "A letter.", "amount": 100, "until": 60},
                  **changes)  # fmt: skip


def _answer(yes: bool) -> None:
    found = state.load()
    letters.answer(found, yes, 10)
    state.save(found)


def _year(seed: int) -> tuple[dict, list[str]]:
    rng = Random(seed)
    found, news = model.first(rng), []
    for day in range(120):
        news += model.advance(found, rng, winter=day % 32 >= 24, trade=100)
    return found, news


def test_the_same_seed_gives_the_same_neighbour_and_another_seed_another():
    assert _year(5) == _year(5)
    assert _year(5) != _year(6)


def test_over_many_years_the_other_island_lives_and_has_its_troubles():
    ends = [_year(seed) for seed in range(40)]
    assert all(0 <= s["food"] <= 45 and 0 <= s["mood"] <= 100 for s, _news in ends)
    starving = [s for s, _news in ends if s["food"] < 1]
    assert len(starving) < 10
    assert all(1 <= len(news) <= 20 for _s, news in ends)


def test_a_free_trade_treaty_makes_the_boat_cheaper_and_pays_us_more(world):
    items, abroad = get_item_manager(), get_neighbour_manager()
    _other()
    before = items.wholesale_price("medicine")
    _letter("trade")
    _answer(True)
    assert items.wholesale_price("medicine") < before
    assert abroad.export_factor(10) > 1
    assert "Free trade with Malden" in " ".join(get_governance_manager().laws_text())


async def test_a_vote_that_repeals_the_treaty_breaks_it_and_they_put_a_tariff_on_us(world):
    _letter("trade", money=5000)
    _answer(True)
    regard = state.load()["regard"]
    town.end_law(treaties.in_force()["trade"])
    await get_neighbour_manager().on_round(village_time.round_at(2, days.HOUR))
    found = state.load()
    assert found["signed"] == [] and found["regard"] < regard - 20 and found["tariff"] > 0
    assert get_neighbour_manager().import_factor(30) > 1
    assert events.latest(20, kind="treaty_broken")[0]["data"]["by_us"]


def test_paying_a_demand_costs_the_treasury_and_refusing_costs_a_tariff(world):
    _letter("demand", money=100)
    had = get_economy_manager().treasury()
    _answer(True)
    assert get_economy_manager().treasury() == had - 100 and state.load()["money"] == 200
    _letter("demand")
    _answer(False)
    assert state.load()["tariff"] == 30


def test_a_yes_the_treasury_cannot_pay_is_refused_and_the_letter_still_waits(world):
    _letter("aid")
    get_economy_manager().treasury_add(-get_economy_manager().treasury())
    with pytest.raises(Refused):
        _answer(True)
    assert state.load()["letter"]["kind"] == "aid"


def test_a_proud_governor_is_hurt_twice_as_much_by_a_no(world):
    _letter("aid")
    _answer(False)
    kind = state.load()["regard"]
    _letter("aid", governor={"name": "Orrin Vass", "character": "proud"})
    _answer(False)
    assert state.load()["regard"] == 2 * kind


async def test_only_the_governor_reads_the_letter_and_answers_it_in_a_turn(world):
    town.set_office("mayor", "cyrus", 0)
    _letter("pact", regard=40)
    abroad = get_neighbour_manager()
    assert "LETTER FROM MALDEN" in abroad.todo("cyrus")[0] and abroad.todo("mira") == []
    world.script["cyrus"] = [[call("answer_letter", agree=True)],
                             [call("end_turn", mood="fine", intention="carry on")]]  # fmt: skip
    await get_turn_manager().run_turn("cyrus", "regular", 4)
    assert "aid" in treaties.in_force() and state.load()["letter"] is None


def test_an_unanswered_letter_is_a_no_but_without_a_governor_nobody_is_blamed(world):
    town.set_office("mayor", None, 0)
    found = _letter("aid")
    letters.expire(found, 60)
    assert found["letter"] is None and found["regard"] == 0
    town.set_office("mayor", "cyrus", 0)
    found = _letter("aid")
    letters.expire(found, 60)
    assert found["regard"] < 0


async def test_an_angry_neighbour_closes_the_sea_for_a_while(world):
    _other(regard=-70)
    morning = village_time.round_at(2, days.HOUR)
    await get_neighbour_manager().on_round(morning)
    assert get_neighbour_manager().import_factor(morning + 1) > 1.2
    assert get_neighbour_manager().import_factor(morning + 80) == pytest.approx(1.0)


def test_people_we_take_in_wait_for_the_boat_once(world):
    _letter("refugees", trouble={"kind": "fire", "words": "a fire", "days": 3, "asked": True})
    _answer(True)
    assert get_neighbour_manager().take_arrivals() == letters.REFUGEES
    assert get_neighbour_manager().take_arrivals() == 0


def test_a_world_without_a_neighbour_hears_static_and_pays_the_usual_price(world):
    get_sim_settings_manager().set_values({"NEIGHBOUR": False})
    _other(tariff=30)
    assert get_neighbour_manager().import_factor(5) == 1.0
    assert get_neighbour_manager().view(5) is None
    assert world_state.get("neighbour")


async def test_refugees_become_villagers_when_the_boat_is_in(settings, fake):
    sim_id, own, _map = simulations.create(settings, "Open doors", "lemnos", 3, {},
                                           ["mira", "jonas", "rex"])  # fmt: skip
    get_runtime_manager().open(own)
    simulations.set_open(sim_id, own)
    try:
        _other(arrivals=2)
        await migrants.on_round(2)  # no boat yet
        assert len(bodies.living()) == 3
        world_state.set_value("boat_until", 99)
        await migrants.on_round(3)
        assert len(bodies.living()) == 5
        assert len(events.latest(20, kind="newcomer_arrived")) == 2
    finally:
        simulations.set_open(None, None)
