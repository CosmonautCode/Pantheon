"""Daily money of the state (plan 14 E5, E8): house upkeep at 07:00, public salaries at 18:00,
paid for the share of an 8-shift day worked (all wages are paid at 18:00 the same way).

Upkeep a villager cannot pay becomes a debt; after 3 days the Clerk warns them in public, after
5 the Bank takes the debt over as an overdue loan (a third of each wage repays it).
"""

from __future__ import annotations

import json

from app import defaults
from app.foundation.common_service import agents, village_time
from app.foundation.database_service.repositories import bodies, events, town, world_state
from app.world.economy_service.functions import (
    bank,
    bank_requests,
    econ_rules,
    ledger,
    workday,
)

__all__ = [
    "SALARY_HOUR",
    "UPKEEP_HOUR",
    "add_debt",
    "debts",
    "on_round",
    "todo",
]

UPKEEP_HOUR, SALARY_HOUR = defaults.UPKEEP_HOUR, defaults.SALARY_HOUR
WARN_DAYS, BANK_DAYS = defaults.DEBT_WARN_DAYS, defaults.DEBT_BANK_DAYS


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


def _servants(workplaces: dict[str, str]) -> list[tuple[str, int, str]]:
    """``(villager, full-day salary, where they work)`` for every public servant."""
    rules = econ_rules.get()
    found = [(s, int(rules["salary"]), place) for s, place in workplaces.items()
             if place in rules["public_jobs"]]  # fmt: skip
    found += [(s, int(r["salary"]), r["place"]) for s, r in defaults.PUBLIC_ROLES.items()]
    return found


def _salaries(round_no: int, workplaces: dict[str, str], on_leave: set[str]) -> None:
    rules = econ_rules.get()
    mayor = town.holder("mayor")
    council = json.loads(world_state.get("council") or "[]")
    # The mayor and council are paid with the same priority as the servants (in this order).
    officials = [(mayor, int(rules["mayor_salary"]))] if mayor else []
    officials += [(c, int(rules["councillor_salary"])) for c in council]
    unpaid = []
    for slug, full in [(m, s) for m, s in officials] + [
        (s, f) for s, f, _ in _servants(workplaces)
    ]:
        body = bodies.get(slug)
        official = any(slug == o for o, _ in officials)
        share = 1.0 if official or slug in on_leave else workday.day_share(slug, round_no)
        pay = round(full * share)
        if body is None or body.status == "faded" or not pay:
            continue
        if ledger.treasury() < pay:
            unpaid.append(body.first_name)
            continue
        ledger.treasury_add(-pay)
        ledger.earn(slug, pay)
    if unpaid:
        who = agents.name_of(mayor) if mayor else "nobody (there is no mayor)"
        _clerk(
            round_no,
            "salary_unpaid",
            f"The Clerk announces: the Treasury cannot pay "
            f"{', '.join(unpaid)} today. The mayor is {who}.",
            unpaid=unpaid,
        )


def _banker_wage(round_no: int, workplaces: dict[str, str]) -> None:
    """The Bank pays its banker from its reserve, for the share of the day worked there."""
    banker = next((s for s, place in workplaces.items() if place == "bank"), None)
    pay = (
        round(int(econ_rules.get()["banker_wage"]) * workday.day_share(banker, round_no, "bank"))
        if banker
        else 0
    )
    if pay and bank.reserve() >= pay:
        bank.add_reserve(-pay)
        ledger.earn(banker, pay)


def _gig(round_no: int, workplaces: dict[str, str], event: tuple | None) -> None:
    """The last hour of a calendar event: a performer there is paid a fee by the Treasury."""
    if not event or village_time.hour_of(round_no) != event[3] - 1:
        return
    fee = int(econ_rules.get()["gig_fee"])
    for slug, place in workplaces.items():
        body = bodies.get(slug)
        if place == "park" and body and body.place == event[1] and ledger.treasury() >= fee:
            ledger.treasury_add(-fee)
            ledger.earn(slug, fee)
            _clerk(
                round_no,
                "gig_paid",
                f"{body.name} performed at the {event[0]} and was paid £{fee} by the Treasury.",
                target=slug,
            )


def on_round(
    round_no: int,
    workplaces: dict[str, str],
    on_leave: set[str] | None = None,
    event: tuple | None = None,
) -> None:
    _gig(round_no, workplaces, event)
    hour = village_time.hour_of(round_no)
    if hour == UPKEEP_HOUR:
        _upkeep(round_no)
    if hour == SALARY_HOUR:
        _salaries(round_no, workplaces, on_leave or set())
        _banker_wage(round_no, workplaces)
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
