"""Plan 14 batch B: work for everyone (E4), salaries (E5), Bank loans (E7), upkeep (E8) and
public jobs (E9)."""

from __future__ import annotations

from app.foundation.database_service.repositories import (
    bodies,
    commitments,
    events,
    town,
    world_state,
)
from app.sim.turn_service import get_turn_manager
from app.world.economy_service import get_economy_manager
from app.world.economy_service.functions import bank, payroll
from app.world.work_service import get_work_manager
from tests.fakes import call

END = [call("end_turn", mood="fine", intention="carry on")]
H07, H18, H00 = 1, 12, 18  # rounds on day 1 at 07:00, 18:00 and (day 2) 00:00


async def _turn(world, slug: str, *steps, round_no: int = 4) -> None:
    world.script[slug] = [*[[s] for s in steps], END]
    await get_turn_manager().run_turn(slug, "regular", round_no)


async def test_every_villager_can_work_a_shift_at_their_own_workplace(world):
    bodies.update("nell", place="tavern", credits=0, energy=80)
    await _turn(world, "nell", call("work"), round_no=7)  # 13:00: the Tavern opens at noon
    assert get_economy_manager().shifts_today("nell", 7) == 1
    assert bodies.get("nell").credits == 0  # a shift pays nothing by itself (plan 15)


async def test_public_servants_are_paid_a_salary_from_the_treasury_when_they_worked(world):
    economy = get_economy_manager()
    bodies.update("rex", place="watch_house", credits=0, energy=80)
    await _turn(world, "rex", call("work"))
    assert bodies.get("rex").credits == 0  # salary, not wages
    before = economy.treasury()
    economy.on_round(H18, get_work_manager().workplaces())
    assert bodies.get("rex").credits == 2 and economy.treasury() == before - 2  # 1 of 8 shifts


def test_an_empty_treasury_leaves_salaries_unpaid_and_says_so(world):
    world_state.set_value("treasury", 0)
    events.append(H18 - 2, "worked", actor="mira", place="clinic", text="worked", data={})
    get_economy_manager().on_round(H18, get_work_manager().workplaces())
    notices = [e for e in events.latest(20) if e["kind"] == "salary_unpaid"]
    assert notices and "Mira" in notices[-1]["text"]


def test_upkeep_is_paid_at_seven_and_unpaid_upkeep_passes_to_the_bank(world):
    economy = get_economy_manager()
    bodies.update("odette", credits=0)
    before = economy.treasury()
    for day in range(5):
        payroll.on_round(H07 + 24 * day, {})
        if day < 4:
            assert payroll.debts()["odette"]["owed"] == 2 * (day + 1)
    assert "odette" not in payroll.debts()
    assert bank.loans_of("odette")[0]["amount"] == 10
    assert economy.treasury() > before  # everyone else paid, and the Bank paid Odette's share


async def test_the_banker_decides_loans_and_overdue_wages_repay_a_third(world):
    bodies.update("hugo", place="bank", status="awake")
    bodies.update("silas", place="bank", credits=0)
    await _turn(world, "silas", call("apply_for_loan", amount=40, days=1))
    assert bodies.get("silas").credits == 0  # waiting for Hugo
    await _turn(world, "hugo", call("approve_loan", villager="Silas"))
    assert bodies.get("silas").credits == 40
    loan = bank.loans_of("silas")[0]
    assert loan["amount"] == 48  # 20% interest
    taken = get_economy_manager().garnish("silas", 10, loan["due_round"] + 1)
    assert taken == 3  # a third of a €10 wage goes to the Bank once overdue


async def test_the_bank_rule_refuses_when_the_banker_is_away_and_wages_are_too_low(world):
    bodies.update("hugo", place="cafe")
    bodies.update("odette", place="bank", credits=0)
    await _turn(world, "odette", call("apply_for_loan", amount=50, days=2))
    assert bodies.get("odette").credits == 0 and not bank.loans_of("odette")


async def test_a_public_job_is_paid_from_the_treasury_when_finished(world):
    town.set_office("mayor", "cyrus", 0)
    economy = get_economy_manager()
    before = economy.treasury()
    await _turn(world, "cyrus", call("post_public_job", task="Repair the Market", pay=12))
    assert economy.treasury() == before - 12
    job = commitments.involving("jobs", "treasury", ("open",))[0]
    bodies.update("vince", place="square", credits=0)
    await _turn(world, "vince", call("take_job", job_id=job["id"]))
    await _turn(world, "vince", call("finish_job", job_id=job["id"]))
    assert bodies.get("vince").credits == 12


async def test_a_working_day_is_affordable_and_capped_at_eight_shifts(world):
    bodies.update("jonas", place="farm", energy=80, credits=0)
    await _turn(world, "jonas", call("work"))
    assert bodies.get("jonas").energy == 78  # a shift costs 2 energy
    for _ in range(7):
        events.append(4, "worked", actor="jonas", place="farm", text="worked", data={"pay": 10})
    before = bodies.get("jonas").credits
    await _turn(world, "jonas", call("work"), round_no=5)
    assert bodies.get("jonas").credits == before  # the ninth shift is refused
