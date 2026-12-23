"""Building money adds up (the user's rule of 2026-12-23): a budget is the materials at the
Market price and the work at the builders' and the foreman's wages. It sits in the public works
account, is paid to villagers, and what is left goes back to the Treasury. A project can be
cancelled: the unspent budget returns and the materials go to the Government Hall's store."""

from __future__ import annotations

import pytest

from app.foundation.common_service.models.tools import Refused
from app.foundation.database_service.repositories import bodies, hall_store, town, world_state
from app.insight.inspect_service.functions import works_view
from app.sim.turn_service import get_turn_manager
from app.world.construction_service import get_construction_manager
from app.world.construction_service.functions import contracts, kinds, ledger, payments
from app.world.economy_service import get_economy_manager
from app.world.governance_service.functions import laws, proposal_forms
from app.world.map_service import get_map_manager
from app.world.map_service.functions import custom, places, tiles
from tests.fakes import call

KEY = "budget-test"


@pytest.fixture
def own_map(world):
    before = places.current().key
    data = custom.to_data("lemnos").model_copy(update={"key": KEY, "builtin": False})
    data = data.model_copy(update={"places": {k: v for k, v in data.places.items()
                                              if k != "library"}})  # fmt: skip
    custom.register(data)
    places.select(KEY)
    tiles.clear()
    yield data
    custom.unregister(KEY)
    places.select(before)
    tiles.clear()


def _open(wage: int = 16, foreman: int | None = 32) -> dict:
    details = {"build": "library", "villager": "kodi", "amount": wage}
    if foreman:
        details["foreman_wage"] = foreman
    laws.enact({"kind": "construction", "id": 1, "text": "Build it.", "details": details}, 3)
    contract = contracts.active()[-1]
    return contracts.choose_site(contract["id"], 1, "kodi", 4)


def _supply(contract: dict) -> dict:
    for k in contracts.MATERIALS:
        payments.deliver(contract, "mira", k, contract["need"][k])
    return contracts.get(contract["id"])


def _money() -> int:
    return get_economy_manager().money_supply()["total"]


def test_the_budget_is_the_materials_and_the_work_at_the_dearer_wage():
    cost = kinds.Cost(4, 3, 6, 4, 24)
    materials = 6 * 4 + 4 * 3
    assert kinds.budget(cost, 16, 24) == materials + 24 * 2  # €2 an hour either way
    assert kinds.budget(cost, 16, 48) == materials + 24 * 4  # the foreman's €6 counts 1.5
    assert kinds.budget(cost, 16, 24, {"parts": 4}) == 6 * 4 + 24 * 2  # parts in the hall


def test_the_budget_moves_to_public_works_and_no_money_is_lost(own_map):
    before, treasury = _money(), get_economy_manager().treasury()
    contract = _open()
    assert get_economy_manager().works_fund() == contract["total"] == contract["budget"]
    assert get_economy_manager().treasury() == treasury - contract["total"]
    assert _money() == before


def test_builders_and_the_foreman_are_paid_their_wages_and_the_rest_comes_back(own_map):
    bodies.update("mira", credits=0)
    bodies.update("kodi", credits=0)
    before, treasury = _money(), get_economy_manager().treasury()
    contract = _supply(_open(wage=16, foreman=32))
    paid_for = contract["spent"]["materials"]  # the deliveries went to Mira
    payments.work_hour(contracts.get(contract["id"]), "mira", 5)
    payments.work_hour(contracts.get(contract["id"]), "kodi", 5)
    assert bodies.get("mira").credits == paid_for + 2 and bodies.get("kodi").credits == 4
    while contracts.get(contract["id"])["status"] != "done":
        payments.work_hour(contracts.get(contract["id"]), "mira", 5)
    done = contracts.get(contract["id"])
    spent = done["spent"]
    assert spent["materials"] + spent["builders"] + spent["foreman"] + done["returned"] == (
        done["total"]
    )
    assert get_economy_manager().works_fund() == 0 and _money() == before
    assert get_economy_manager().treasury() == treasury - done["total"] + done["returned"]


def test_a_cancelled_project_returns_its_budget_and_keeps_its_materials(own_map):
    treasury = get_economy_manager().treasury()
    contract = _supply(_open())
    paid = contract["total"] - contract["budget"]
    line = get_construction_manager().cancel(contract["id"], 6, "cyrus", "no money")
    assert "back in the Treasury" in line
    assert get_economy_manager().treasury() == treasury - paid
    assert get_economy_manager().works_fund() == 0
    assert hall_store.count("construction_material") == contract["need"]["construction_material"]
    assert get_map_manager().place(contract["site"]) is None
    assert not contracts.active()
    cheaper = contracts.check("library", 16, 32)[2]
    assert cheaper < contract["total"]  # the next library uses the stored materials
    again = _open()
    assert again["have"]["construction_material"] == again["need"]["construction_material"]
    assert hall_store.count("construction_material") == 0


def test_the_village_can_vote_to_cancel_a_project(own_map):
    contract = _open()
    assert proposal_forms.details("cancel_construction", None, contract["id"], None, None,
                                  None, None) == {"contract": contract["id"]}  # fmt: skip
    with pytest.raises(Refused, match="Name the building project"):
        proposal_forms.details("cancel_construction", None, None, None, None, None, None)
    text = laws.enact({"kind": "cancel_construction", "id": 2, "text": "Stop it.",
                       "details": {"contract": contract["id"]}}, 7)  # fmt: skip
    assert "cancelled" in text and contracts.get(contract["id"])["status"] == "cancelled"


async def test_the_governor_cancels_a_project_at_the_government_hall(own_map, world):
    contract = _open()
    town.set_office("mayor", "cyrus", 0)
    bodies.update("cyrus", place="town_hall")
    world.script["cyrus"] = [[call("cancel_construction", contract_id=contract["id"],
                                   reason="the Treasury needs it")],
                             [call("end_turn", mood="firm", intention="save money")]]  # fmt: skip
    await get_turn_manager().run_turn("cyrus", "regular", 8)
    assert contracts.get(contract["id"])["status"] == "cancelled"


def test_a_proposal_carries_the_foremans_wage(own_map):
    found = proposal_forms.details("construction", "Kodi", 16, "library", None, None, None, 40)
    assert found["foreman_wage"] == 40 and found["budget"] == contracts.check("library", 16, 40)[2]


def test_an_older_saves_budgets_join_the_public_works_account_once(own_map):
    contract = _open()
    world_state.set_value("works_fund", 0)  # as before: the budget was in no account
    world_state.set_value("works_fund_adopted", "")
    ledger.adopt()
    ledger.adopt()
    assert get_economy_manager().works_fund() == contract["budget"]


def test_public_works_show_each_projects_budget_and_where_it_went(own_map):
    contract = _supply(_open())
    get_construction_manager().cancel(contract["id"], 6, None)
    shown = works_view.works()[0]
    assert shown["status"] == "cancelled" and shown["total"] == contract["total"]
    assert shown["spent"]["materials"] > 0 and shown["returned"] == contract["budget"]
