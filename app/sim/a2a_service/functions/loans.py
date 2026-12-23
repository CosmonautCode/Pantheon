"""Loans (doc 05 section 4): offered, accepted, repaid or defaulted, with fixed trust
effects. ``check_due`` runs at the start of every round.
"""

from __future__ import annotations

from pydantic_ai import RunContext

from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import ANY_TURN, Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import bodies, commitments, events, relationships
from app.sim.a2a_service.functions import common, feelings
from app.world.economy_service import get_economy_manager

__all__ = ["TOOLS", "accept_loan", "ask_for_loan", "can_ask", "check_due", "lend", "repay",
           "todo_lines"]  # fmt: skip

ASK_HOURS = 24  # a wish for a loan waits this long
SHORT, SPARE = 10, 40  # euros: who may ask, and who could lend


def _first(slug: str) -> str:
    return agents.name_of(slug).split()[0]


async def lend(ctx: RunContext[TurnRun], villager: str, amount: int, due_in_hours: int) -> str:
    """Offer a loan to a villager here. The money moves when they accept it.

    Args:
        villager: Who you lend to.
        amount: How much, in euros.
        due_in_hours: When it must be paid back, in village hours.
    """
    run = ctx.deps
    body = await common.reach(run, villager)
    if amount <= 0:
        raise Refused("Lend at least €1.")
    get_economy_manager().spend(run.slug, amount, "That loan")
    loan = commitments.add(
        "loans",
        lender=run.slug,
        borrower=body.slug,
        amount=amount,
        due_round=run.round + max(2, due_in_hours),
        created_round=run.round,
    )
    for wish in _asked(body.slug):  # this answers what they asked
        if wish["lender"] == run.slug:
            commitments.update("loans", wish["id"], status="withdrawn", only_if="asked")
    events.record(
        run,
        "lent",
        f"{_first(run.slug)} offered {body.first_name} a loan of €{amount}.",
        target=body.slug,
        data={"loan": loan},
    )
    return f"Loan #{loan} is offered. The €{amount} is held until they accept."


async def ask_for_loan(ctx: RunContext[TurnRun], villager: str, amount: int, days: int) -> str:
    """Ask someone here to lend you money. They decide.

    Args:
        villager: Who you ask.
        amount: How much, in euros.
        days: In how many days you pay it back (1 to 7).
    """
    run = ctx.deps
    body = await common.reach(run, villager)
    if amount <= 0 or not 1 <= days <= 7:
        raise Refused("Ask for at least €1, for 1 to 7 days.")
    if any(r["lender"] == body.slug for r in _asked(run.slug)):
        raise Refused(f"You asked {body.first_name} already. Wait for an answer.")
    loan = commitments.add("loans", lender=body.slug, borrower=run.slug, amount=amount,
                           due_round=run.round + ASK_HOURS, created_round=run.round)  # fmt: skip
    commitments.update("loans", loan, status="asked")
    events.record(run, "asked_loan", f"{_first(run.slug)} asked {body.first_name} to lend "
                  f"€{amount} for {days} days.", target=body.slug, public=False,
                  data={"amount": amount, "days": days})  # fmt: skip
    return f"You asked {body.first_name} for €{amount}. They may offer you a loan."


def _asked(slug: str) -> list[dict]:
    return [r for r in commitments.involving("loans", slug, ("asked",)) if r["borrower"] == slug]


def can_ask(slug: str) -> bool:
    """Short of cash, and not already waiting for two answers."""
    body = bodies.get(slug)
    return bool(body) and body.credits < SHORT and len(_asked(slug)) < 2


def _who_could(slug: str) -> list[str]:
    """Those with cash to spare who like this villager, the closest first."""
    found = []
    for body in bodies.living():
        if body.slug == slug or body.credits < SPARE:
            continue
        with agents.use(body.slug):
            row = relationships.get(slug) or {}
        if row.get("trust", 50) >= 50 and row.get("feeling", 0) >= 10:
            found.append((row["feeling"], _first(body.slug)))
    return [name for _feeling, name in sorted(found, reverse=True)[:3]]


async def accept_loan(ctx: RunContext[TurnRun], loan_id: int) -> str:
    """Accept a loan offered to you.

    Args:
        loan_id: The loan's number.
    """
    run = ctx.deps
    found = commitments.get("loans", loan_id)
    if not found or found["borrower"] != run.slug or found["status"] != "offered":
        raise Refused(f"There is no loan #{loan_id} offered to you.")
    commitments.update("loans", loan_id, status="open", only_if="offered")
    get_economy_manager().earn(run.slug, found["amount"])
    events.record(
        run,
        "borrowed",
        f"{_first(run.slug)} accepted a loan of €{found['amount']} from {_first(found['lender'])}.",
        target=found["lender"],
    )
    return f"You have the €{found['amount']}. Repay it on time."


async def repay(ctx: RunContext[TurnRun], loan_id: int, amount: int) -> str:
    """Pay back some or all of a loan.

    Args:
        loan_id: The loan's number.
        amount: How much you pay now, in euros.
    """
    run = ctx.deps
    found = commitments.get("loans", loan_id)
    if not found or found["borrower"] != run.slug or found["status"] != "open":
        raise Refused(f"You have no open loan #{loan_id}.")
    owed = found["amount"] - found["repaid"]
    pay = max(1, min(amount, owed))
    if found["lender"] == "bank":
        get_economy_manager().spend(run.slug, pay, "That payment")
        done = get_economy_manager().repay_bank(found, pay)
        events.record(run, "repaid", f"{_first(run.slug)} repaid €{pay} to the Bank.",
                      data={"loan": loan_id, "public_record": done})  # fmt: skip
        return f"Paid {pay}. " + ("The loan is settled." if done else f"{owed - pay} still owed.")
    get_economy_manager().transfer(run.slug, found["lender"], pay, "That payment")
    done = pay == owed
    commitments.update(
        "loans", loan_id, repaid=found["repaid"] + pay, status="repaid" if done else "open"
    )
    if done:
        feelings.deed(found["lender"], run.slug, "loan_repaid", run.round, "repaid in full")
    events.record(
        run,
        "repaid",
        f"{_first(run.slug)} repaid €{pay} to {_first(found['lender'])}.",
        target=found["lender"],
        data={"loan": loan_id, "public_record": done},
    )
    return f"Paid {pay}. " + ("The loan is settled." if done else f"{owed - pay} still owed.")


def check_due(round_no: int) -> None:
    """Loans past their time are defaulted; loans never accepted go back to the lender."""
    for found in commitments.overdue("loans", round_no, ("open",)):
        if found["lender"] == "bank":
            continue  # the Bank has its own grace period and wage deduction
        if commitments.update("loans", found["id"], status="defaulted", only_if="open"):
            feelings.deed(
                found["lender"], found["borrower"], "loan_defaulted", round_no, "did not repay"
            )
            events.append(
                round_no,
                "loan_defaulted",
                actor=found["borrower"],
                target=found["lender"],
                data={"public_record": True},
                text=f"{_first(found['borrower'])} did not repay a loan to "
                f"{_first(found['lender'])}.",
            )
    for found in commitments.overdue("loans", round_no, ("asked",)):
        commitments.update("loans", found["id"], status="withdrawn", only_if="asked")
    for found in commitments.overdue("loans", round_no, ("offered",)):
        if commitments.update("loans", found["id"], status="withdrawn", only_if="offered"):
            get_economy_manager().earn(found["lender"], found["amount"])


def todo_lines(slug: str) -> list[str]:
    lines = [f"{_first(r['borrower'])} asks you to lend them €{r['amount']}. Offer it with lend, "
             "or tell them no." for r in commitments.involving("loans", slug, ("asked",))
             if r["lender"] == slug][:2]  # fmt: skip
    if can_ask(slug) and (names := _who_could(slug)):
        lines.append(f"You are short of money. {' or '.join(names)} could lend you some: "
                     "ask_for_loan when you meet.")  # fmt: skip
    for loan in commitments.involving("loans", slug, ("open", "offered")):
        if loan["lender"] == "bank":
            continue  # the economy's to-do shows Bank loans
        owed = loan["amount"] - loan["repaid"]
        if loan["borrower"] == slug:
            state = "offered to you" if loan["status"] == "offered" else "you owe"
            lines.append(f"Loan #{loan['id']}: {state} €{owed} to {_first(loan['lender'])}")
        else:
            lines.append(f"Loan #{loan['id']}: {_first(loan['borrower'])} owes you €{owed}")
    return lines


TOOLS = (
    ToolDef(lend, minutes=2, kinds=ANY_TURN),
    ToolDef(ask_for_loan, tier="situational", needs=frozenset({"short_of_money"}), minutes=2,
            kinds=ANY_TURN),
    ToolDef(
        accept_loan,
        tier="situational",
        needs=frozenset({"loan_offered"}),
        minutes=1,
        kinds=ANY_TURN,
    ),
    ToolDef(repay, tier="situational", needs=frozenset({"in_debt"}), minutes=2, kinds=ANY_TURN),
)
