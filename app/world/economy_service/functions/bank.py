"""The Bank (plan 14 E7): savings, the reserve, loans to villagers, interest and defaults.

Bank loans live in the shared ``loans`` table with ``lender = "bank"``. The reserve is the
Bank's cash: its capital plus deposits, less what is out on loan.
"""

from __future__ import annotations

import json

from app.foundation.common_service.models.tools import Refused
from app.foundation.database_service.repositories import (
    bodies,
    commitments,
    events,
    metric_flows,
    world_state,
)
from app.mind.relationship_service import get_relationship_manager
from app.world.economy_service.functions import econ_rules, ledger

__all__ = [
    "BANK",
    "check",
    "DEFAULT_GRACE",
    "GARNISH",
    "daily",
    "deposit",
    "garnish",
    "lendable",
    "loans_of",
    "make_loan",
    "outstanding",
    "receive",
    "take_over_debt",
    "reserve",
    "rule_allows",
    "savings",
    "withdraw",
]

BANK = "bank"
GARNISH = 3  # an overdue borrower gives the Bank a third of each wage
LOW_STANDING = 30  # the rule lends to nobody the village distrusts
DEFAULT_GRACE = 72  # hours past due before a loan is defaulted
BAN_HOURS = 7 * 24


def savings() -> dict[str, int]:
    return json.loads(world_state.get("bank_savings") or "{}")


def _save(found: dict[str, int]) -> None:
    world_state.set_value("bank_savings", json.dumps(found))


def reserve() -> int:
    saved = world_state.get("bank_cash")
    if saved is None:  # first use: the capital plus what was saved before the reserve existed
        return int(econ_rules.get()["bank_capital"]) + sum(savings().values())
    return int(saved)


def add_reserve(amount: int) -> int:
    balance = reserve() + amount
    world_state.set_value("bank_cash", balance)
    metric_flows.add(
        world_state.get_int("round"),
        money_earned=max(0, amount),
        money_spent=max(0, -amount),
    )
    return balance


def deposit(slug: str, amount: int) -> int:
    if amount <= 0:
        raise Refused("Deposit at least £1.")
    ledger.spend(slug, amount, "A deposit at the Bank")
    found = savings()
    found[slug] = found.get(slug, 0) + amount
    _save(found)
    add_reserve(amount)
    return found[slug]


def withdraw(slug: str, amount: int) -> int:
    found = savings()
    if amount <= 0 or amount > found.get(slug, 0):
        raise Refused(f"You have £{found.get(slug, 0)} saved.")
    if amount > reserve():
        raise Refused(f"The Bank holds only £{reserve()} in cash today. Try a smaller sum.")
    found[slug] -= amount
    _save(found)
    add_reserve(-amount)
    return ledger.earn(slug, amount)


def loans_of(slug: str, statuses: tuple[str, ...] = ("open",)) -> list[dict]:
    return [
        x
        for x in commitments.involving("loans", slug, statuses)
        if x["lender"] == BANK and x["borrower"] == slug
    ]


def outstanding() -> int:
    total = 0
    for body in bodies.all_bodies():
        total += sum(x["amount"] - x["repaid"] for x in loans_of(body.slug))
    return total


def lendable() -> int:
    """What the Bank may still lend: its share of the reserve, less what is out already."""
    share = float(econ_rules.get()["lend_share"])
    return max(0, int((reserve() + outstanding()) * share) - outstanding())


def _recent_wages(slug: str, round_no: int) -> int:
    since = round_no - 72
    return (
        sum(
            int(e["data"].get("pay", 0))
            for e in events.latest(2000, kind="worked")
            if e["actor"] == slug and e["round"] >= since
        )
        // 3
    )


def _banned(slug: str, round_no: int) -> bool:
    return any(
        x["status"] == "defaulted" and round_no - x["due_round"] < DEFAULT_GRACE + BAN_HOURS
        for x in loans_of(slug, ("defaulted",))
    )


def rule_allows(slug: str, amount: int, round_no: int) -> str | None:
    """``None`` when the rule approves, else the reason it refuses."""
    if _banned(slug, round_no):
        return "you defaulted on a Bank loan this week"
    if loans_of(slug):
        return "you already have a Bank loan open"
    if get_relationship_manager().standing(slug) < LOW_STANDING:
        return "your standing in the village is too low"
    if amount > 5 * max(1, _recent_wages(slug, round_no)):
        return "that is more than five days of your recent wages"
    return None


def check(amount: int, days: int) -> None:
    if not 10 <= amount <= int(econ_rules.get()["max_loan"]):
        raise Refused(f"The Bank lends £10 to £{econ_rules.get()['max_loan']}.")
    if not 1 <= days <= 7:
        raise Refused("Loans run 1 to 7 days.")
    if amount > lendable():
        raise Refused(f"The Bank can lend only £{lendable()} today.")


def make_loan(slug: str, amount: int, days: int, round_no: int) -> int:
    """Pay out ``amount``; the borrower owes it plus interest. Returns the loan id."""
    check(amount, days)
    owed = round(amount * (1 + float(econ_rules.get()["loan_interest"]) / 100))
    loan = commitments.add(
        "loans",
        lender=BANK,
        borrower=slug,
        amount=owed,
        due_round=round_no + 24 * days,
        created_round=round_no,
    )
    commitments.update("loans", loan, status="open")
    add_reserve(-amount)
    ledger.earn(slug, amount)
    return loan


def receive(loan: dict, pay: int) -> bool:
    """Book ``pay`` against a Bank loan. Returns True when it is settled."""
    owed = loan["amount"] - loan["repaid"]
    pay = min(pay, owed)
    done = pay >= owed
    commitments.update(
        "loans",
        loan["id"],
        repaid=loan["repaid"] + pay,
        status="repaid" if done else loan["status"],
    )
    add_reserve(pay)
    return done


def garnish(slug: str, pay: int, round_no: int) -> int:
    """A third of a wage to an overdue Bank loan. Returns what was taken from ``pay``."""
    late = [x for x in loans_of(slug) if x["due_round"] < round_no]
    if not late or pay <= 0:
        return 0
    take = min(max(1, pay // GARNISH), late[0]["amount"] - late[0]["repaid"])
    receive(late[0], take)
    return take


def daily(round_no: int) -> list[str]:
    """Midnight: interest on savings (when the reserve can pay); defaults. Returns notes."""
    notes = []
    rate = float(econ_rules.get()["savings_rate"]) / 100
    found = savings()
    interest = {s: int(v * rate) for s, v in found.items() if int(v * rate) > 0}
    if interest and sum(interest.values()) <= reserve() - outstanding():
        for slug, gain in interest.items():
            found[slug] += gain
        _save(found)
    for body in bodies.all_bodies():
        for loan in loans_of(body.slug):
            if round_no - loan["due_round"] >= DEFAULT_GRACE:
                commitments.update("loans", loan["id"], status="defaulted", only_if="open")
                notes.append(body.slug)
    return notes


def take_over_debt(slug: str, owed: int, round_no: int) -> int:
    """The Bank buys a villager's upkeep debt: an overdue loan, repaid from wages."""
    loan = commitments.add(
        "loans", lender=BANK, borrower=slug, amount=owed, due_round=round_no, created_round=round_no
    )
    commitments.update("loans", loan, status="open")
    add_reserve(-owed)
    return loan
