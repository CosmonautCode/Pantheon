"""Daily money of the state (plan 14 E5, E8): house upkeep at 07:00, public salaries at 18:00.

Upkeep a villager cannot pay becomes a debt; after 3 days the Clerk warns them in public, after
5 the Bank takes the debt over as an overdue loan (a third of each wage repays it).
"""

from __future__ import annotations

import json

from app.foundation.common_service import agents, village_time
from app.foundation.database_service.repositories import bodies, events, town, world_state
from app.world.economy_service.functions import bank, bank_requests, econ_rules, ledger

__all__ = ["SALARY_HOUR", "UPKEEP_HOUR", "add_debt", "debts", "on_round", "todo"]

UPKEEP_HOUR, SALARY_HOUR = 7, 18
WARN_DAYS, BANK_DAYS = 3, 5


def debts() -> dict[str, dict]:
    return json.loads(world_state.get("upkeep_debt") or "{}")


def _save(found: dict[str, dict]) -> None:
    world_state.set_value("upkeep_debt", json.dumps(found))


def add_debt(slug: str, amount: int) -> None:
    """A debt to the Treasury (unpaid upkeep or an unpaid fine), collected at 07:00."""
    found = debts()
    entry = found.get(slug, {"owed": 0, "days": 0})
    found[slug] = {"owed": entry["owed"] + amount, "days": entry["days"]}
    _save(found)


def _clerk(round_no: int, kind: str, text: str, **data: object) -> None:
    events.append(
        round_no,
        kind,
        actor="clerk",
        place="town_hall",
        text=text,
        data={"reach": "village", **data},
    )


def _upkeep(round_no: int) -> None:
    rate = int(econ_rules.get()["upkeep"])
    found = debts()
    for body in bodies.all_bodies():
        if body.status == "faded":
            continue
        entry = found.get(body.slug, {"owed": 0, "days": 0})
        due = entry["owed"] + rate
        paid = min(due, body.credits)
        if paid:
            ledger.spend(body.slug, paid, "Upkeep")
            ledger.treasury_add(paid)
        owed = due - paid
        if not owed:
            found.pop(body.slug, None)
            continue
        days = entry["days"] + 1
        found[body.slug] = {"owed": owed, "days": days}
        if days == WARN_DAYS:
            _clerk(
                round_no,
                "upkeep_warning",
                f"The Clerk posts a notice: {body.name} owes "
                f"£{owed} in house upkeep, unpaid for {days} days.",
                target=body.slug,
            )
        if days >= BANK_DAYS:
            ledger.treasury_add(owed)  # the Bank pays the Treasury and holds the debt
            bank.take_over_debt(body.slug, owed, round_no)
            found.pop(body.slug, None)
            _clerk(
                round_no,
                "upkeep_to_bank",
                f"{body.name}'s upkeep debt of £{owed} passes to "
                "the Bank. A third of each wage now repays it.",
                target=body.slug,
            )
    _save(found)


def _worked_today(slug: str, round_no: int) -> bool:
    day = village_time.day_of(round_no)
    return any(
        e["actor"] == slug and village_time.day_of(e["round"]) == day
        for e in events.latest(600, kind="worked")
    )


def _salaries(round_no: int, workplaces: dict[str, str], on_leave: set[str]) -> None:
    rules = econ_rules.get()
    servants = [s for s, place in workplaces.items() if place in rules["public_jobs"]]
    mayor = town.holder("mayor")
    unpaid = []
    for slug in servants:
        body = bodies.get(slug)
        absent = slug not in on_leave and not _worked_today(slug, round_no)
        if body is None or body.status == "faded" or absent:
            continue
        if ledger.treasury() < rules["salary"]:
            unpaid.append(body.first_name)
            continue
        ledger.treasury_add(-int(rules["salary"]))
        ledger.earn(slug, int(rules["salary"]))
    if not unpaid:
        council = json.loads(world_state.get("council") or "[]")
        for slug, pay in [(mayor, rules["mayor_salary"])] + [
            (c, rules["councillor_salary"]) for c in council
        ]:
            if slug and ledger.treasury() >= int(pay) > 0:
                ledger.treasury_add(-int(pay))
                ledger.earn(slug, int(pay))
    if unpaid:
        who = agents.name_of(mayor) if mayor else "nobody (there is no mayor)"
        _clerk(
            round_no,
            "salary_unpaid",
            f"The Clerk announces: the Treasury cannot pay "
            f"{', '.join(unpaid)} today. The mayor is {who}.",
            unpaid=unpaid,
        )


def on_round(round_no: int, workplaces: dict[str, str], on_leave: set[str] | None = None) -> None:
    hour = village_time.hour_of(round_no)
    if hour == UPKEEP_HOUR:
        _upkeep(round_no)
    if hour == SALARY_HOUR:
        _salaries(round_no, workplaces, on_leave or set())
    if hour == 0:
        for slug in bank.daily(round_no):
            body = bodies.get(slug)
            _clerk(
                round_no,
                "loan_defaulted",
                f"The Bank records that {body.name if body else slug}"
                " has defaulted on a loan. They cannot borrow again for a week.",
                target=slug,
                public_record=True,
            )


def todo(slug: str, round_no: int, banker: str | None = None) -> list[str]:
    lines = []
    owed = debts().get(slug)
    if owed:
        lines.append(
            f"Debt to the Treasury (upkeep and fines): £{owed['owed']}, unpaid "
            f"{owed['days']} days. It is taken from your cash at 07:00."
        )
    for loan in bank.loans_of(slug):
        left = loan["amount"] - loan["repaid"]
        late = (
            " OVERDUE: a third of each wage goes to the Bank"
            if loan["due_round"] < round_no
            else ""
        )
        lines.append(
            f"Debt: Bank loan #{loan['id']}, £{left} to repay by "
            f"{village_time.label(loan['due_round'])} (repay anywhere).{late}"
        )
    for found in bank_requests.requests() if slug == banker else []:
        if found["slug"] != slug:
            lines.append(
                f"Loan request: {agents.name_of(found['slug'])} asks the Bank for "
                f"£{found['amount']} over {found['days']} days. Decide at the Bank."
            )
    return lines
