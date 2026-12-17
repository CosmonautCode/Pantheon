"""Doc 34 section 5: starting laws of any kind, the new law kinds, and the four presets."""

from __future__ import annotations

import json

import pytest

from app.foundation.common_service import agents
from app.foundation.database_service.repositories import bodies, events, town, turns, world_state
from app.foundation.sim_settings_service import get_sim_settings_manager
from app.sim.turn_service import get_turn_manager
from app.world.economy_service import get_economy_manager
from app.world.economy_service.functions import money_laws
from app.world.governance_service import get_governance_manager
from app.world.governance_service.functions import founding, law_forms, laws, presets, regime
from app.world.justice_service.functions import curfew, warden
from tests.fakes import call

END = [call("end_turn", mood="fine", intention="carry on")]
EXAMPLES = {
    "law": {}, "ban": {"tool": "insult", "villager": "everyone"},
    "close_place": {"place": "black_market"}, "curfew": {"from": 21, "to": 6},
    "punishment": {"fines": 3, "detention": 4}, "votes_suspended": {},
    "basic_income": {"amount": 2}, "state_jobs": {}, "price_cap": {"item": "meal", "amount": 3},
    "wealth_tax": {"threshold": 40, "percent": 10},
}  # fmt: skip


def _found(values: dict) -> None:
    get_sim_settings_manager().set_values(values)
    world_state.set_value("offices_seeded", "")
    for law in town.active_laws():
        town.end_law(law["id"])
    founding.seed(1)


async def _act(world, slug: str, *parts) -> list[dict]:
    world.script[slug] = [list(parts), END]
    outcome = await get_turn_manager().run_turn(slug, "regular", 3)
    with agents.use(slug):
        return turns.calls_of(outcome.turn_id)


@pytest.mark.parametrize("kind", sorted(EXAMPLES))
def test_every_law_kind_can_be_a_starting_law(world, kind):
    _found({"STARTING_LAWS": [{"kind": kind, "text": "", "details": EXAMPLES[kind]}]})
    found = town.laws_of(kind)
    assert found and found[0]["text"] and found[0]["data"]["founding"]


def test_a_text_only_starting_law_still_works(world):
    _found({"STARTING_LAWS": ["No fishing after dark."]})
    assert [law["text"] for law in town.laws_of("law")] == ["No fishing after dark."]


def test_a_bad_starting_law_is_skipped_and_the_world_still_starts(world):
    _found({"STARTING_LAWS": [{"kind": "curfew", "details": {"from": 99}}, "Be kind."]})
    assert not town.laws_of("curfew") and town.laws_of("law")


def test_a_repeal_proposal_ends_a_law(world):
    law_id = town.add_law(None, "curfew", "Curfew.", {"from": 21, "to": 6}, 1)
    note = laws.enact({"kind": "repeal", "details": {"law": law_id}, "id": 9}, 2)
    assert "repealed" in note and not town.laws_of("curfew")


def test_a_ban_for_everyone_refuses_the_tool_but_not_for_the_ruler(world):
    town.add_law(None, "ban", "No insults.", law_forms.check("ban", EXAMPLES["ban"]), 1)
    assert "insult" in laws.banned("mira")
    town.set_office("mayor", "cyrus", 1)
    regime.set_regime("dictatorship")
    assert "insult" not in laws.banned("cyrus") and "insult" in laws.banned("mira")


def test_the_curfew_charges_villagers_outdoors_at_night(world):
    town.add_law(None, "curfew", "Curfew.", {"from": 21, "to": 6}, 1)
    bodies.update("mira", place="square", status="awake")
    bodies.update("rex", place="square", status="awake")  # doc 35: only an officer sees it
    assert "mira" in curfew.on_round(17)  # 23:00
    assert curfew.on_round(18) == [] or "mira" not in curfew.on_round(18)  # once a night
    assert events.latest(5, kind="broke_curfew")


def test_the_punishment_law_multiplies_fines_and_detention(world):
    assert warden._harsher(5, 2) == (5, 2)
    town.add_law(None, "punishment", "Harsh.", {"fines": 3, "detention": 4}, 1)
    assert warden._harsher(5, 2) == (15, 8)


async def test_votes_suspended_refuses_proposals_and_petitions(world):
    town.add_law(None, "votes_suspended", "No votes.", {}, 1)
    bodies.update("mira", place="town_hall")
    found = await _act(world, "mira", call("submit_proposal", kind="law", text="Free speech."))
    assert found[0]["refused"] == 1 and "suspended" in found[0]["result"]


def test_basic_income_is_paid_at_seven_while_the_treasury_can(world):
    town.add_law(None, "basic_income", "Income.", {"amount": 2}, 1)
    bodies.update("mira", credits=0)
    before = get_economy_manager().treasury()
    paid = money_laws.morning()["basic_income"]
    assert bodies.get("mira").credits == 2 and get_economy_manager().treasury() == before - paid


def test_the_wealth_tax_takes_a_share_above_the_threshold(world):
    town.add_law(None, "wealth_tax", "Tax.", {"threshold": 40, "percent": 10}, 1)
    bodies.update("tilly", credits=140)
    money_laws.morning()
    assert bodies.get("tilly").credits == 130


def test_state_jobs_send_takings_to_the_treasury(world):
    town.add_law(None, "state_jobs", "State.", {}, 1)
    before, tilly = get_economy_manager().treasury(), bodies.get("tilly").credits
    get_economy_manager().sale("mira", "tilly", 3, "A meal")
    assert bodies.get("tilly").credits == tilly
    assert get_economy_manager().treasury() == before + 3


def test_a_price_cap_holds_a_price_down(world):
    assert money_laws.capped("meal", 5) == 5
    town.add_law(None, "price_cap", "Cap.", {"item": "meal", "amount": 3}, 1)
    assert money_laws.capped("meal", 5) == 3 and money_laws.capped("bread", 5) == 5


@pytest.mark.parametrize("name", ["dictatorship", "democracy", "communism"])
def test_each_preset_founds_its_government(world, name):
    values = presets.PRESETS[name]["values"]
    _found(get_sim_settings_manager().validate(values))
    assert town.holder("mayor") == "cyrus"
    want = values.get("STARTING_REGIME", "democracy")
    assert get_governance_manager().politics(1)["regime"] == want
    kinds = {law["kind"] for law in town.active_laws()}
    assert len(town.active_laws()) == len(values["STARTING_LAWS"])
    if name == "democracy":
        assert json.loads(world_state.get("council")) == ["odette", "mira"]
    else:
        assert {"close_place"} <= kinds
