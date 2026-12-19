"""Plan 14 batch E: laws with teeth (E14), fines (E15), the calendar (E17), friends and
family (E18)."""

from __future__ import annotations

from app.foundation.common_service import agents
from app.foundation.database_service.repositories import (
    bodies,
    events,
    justice,
    relationships,
    town,
    world_state,
)
from app.foundation.sim_settings_service import get_sim_settings_manager
from app.mind.relationship_service import get_relationship_manager
from app.sim.a2a_service.functions import family
from app.sim.turn_service import get_turn_manager
from app.world.economy_service import get_economy_manager
from app.world.justice_service import get_justice_manager
from app.world.village_service import get_village_manager
from tests.fakes import call

END = [call("end_turn", mood="fine", intention="carry on")]


async def _turn(world, slug: str, *steps, round_no: int = 4) -> None:
    world.script[slug] = [*[[s] for s in steps], END]
    await get_turn_manager().run_turn(slug, "regular", round_no)


async def test_breaking_a_law_files_a_complaint_and_the_fine_goes_to_the_treasury(world):
    town.add_law(1, "law", "No fighting in the Square.", {"tool": "fight", "place": "square"}, 1)
    world_state.set_value("treasury", 100)
    bodies.update("rex", credits=50)
    town.set_office("constable", "kodi", 1)
    bodies.update("kodi", place="square")  # doc 35: an officer sees it, and reports it
    eid = events.append(
        3,
        "punched",
        actor="rex",
        target="silas",
        place="square",
        text="Rex punched Silas.",
        data={},
    )
    justice_mgr = get_justice_manager()
    await justice_mgr.on_round(4)
    charged = [c for c in justice.complaints("reported") if c["accused"] == "rex"]
    assert charged and f"event #{eid}" in charged[0]["what"]
    justice.set_status(charged[0]["id"], "open")  # arrested (test_reporting.py shows how)
    await justice_mgr.on_round(5)  # the Warden rules an hour later
    assert bodies.get("rex").credits == 50 - 25  # €20 fine and €5 damages
    assert get_economy_manager().treasury() == 120
    assert bodies.get("rex").status == "detained"


async def test_a_fine_the_guilty_cannot_pay_becomes_a_debt(world):
    get_sim_settings_manager().set_values({"JURY_TRIALS": False})  # the Warden fines alone
    bodies.update("vince", credits=10)
    bodies.update("rex", place="park")  # doc 35: the watchman sees it
    events.append(3, "killed", actor="vince", target="odette", place="park", text="killed", data={})
    await get_justice_manager().on_round(4)
    for case in justice.complaints("reported"):
        justice.set_status(case["id"], "open")  # arrested
    await get_justice_manager().on_round(5)
    assert get_economy_manager().upkeep_debts()["vince"]["owed"] == 90


def test_the_calendar_names_market_day_on_saturday_and_cuts_prices(world):
    saturday_10 = 24 * 5 + 4  # day 6 is a Saturday; round + 6 = 10:00
    village = get_village_manager()
    assert village.calendar_active("Market day", saturday_10)
    assert any("Market day" in line for line in village.calendar_todo(saturday_10))
    assert not village.calendar_active("Market day", 4)


def _close(a: str, b: str, **values: int) -> None:
    for x, y in ((a, b), (b, a)):
        with agents.use(x):
            get_relationship_manager().row(y)
            relationships.update(y, **values)


async def test_friends_hear_when_the_other_faints(world):
    _close("mira", "jonas", trust=80, feeling=80)
    bodies.update("jonas", status="unconscious", place="clinic")
    assert "jonas" in family.friends("mira")
    assert any("Jonas is unconscious" in line for line in family.todo("mira"))


async def test_a_couple_can_marry_share_a_home_and_the_heir_inherits(world):
    _close("odette", "bram", romance=90, trust=60, feeling=60)
    bodies.update("bram", place="park")
    bodies.update("odette", place="park")
    await _turn(world, "odette", call("propose_marriage", villager="Bram"))
    await _turn(world, "bram", call("accept_marriage", villager="Odette"))
    assert family.spouse("bram") == "odette"
    assert bodies.get("bram").home == bodies.get("odette").home
    bodies.update("odette", status="dead", credits=30)
    bram_cash = bodies.get("bram").credits
    family.inherit(6)
    assert bodies.get("bram").credits == bram_cash + 30
