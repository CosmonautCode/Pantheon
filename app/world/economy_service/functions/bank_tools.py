"""Bank tools (plan 14 E7): save, withdraw, ask for a loan; the banker approves or refuses.

When the banker is at the Bank, a loan request waits for them. When they are not, the Bank's
rule decides at once: no default this week, no open Bank loan, at most five days of wages.
"""

from __future__ import annotations

from pydantic_ai import RunContext

from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import bodies, events
from app.foundation.database_service.repositories import jobs as register
from app.mind.relationship_service import get_relationship_manager
from app.world.economy_service.functions import accounts, bank, bank_requests, econ_rules

__all__ = [
    "BANKER_FEE",
    "TOOLS",
    "apply_for_loan",
    "approve_loan",
    "check_savings",
    "deposit",
    "loan_requests",
    "refuse_loan",
    "banker",
    "withdraw",
]

BANKER_FEE = 2
_BANK = frozenset({"bank"})


def banker() -> str | None:
    """Who keeps the Bank (plan 37: the job register)."""
    return register.keeper_of("bank")


def _first(slug: str) -> str:
    return agents.name_of(slug).split()[0]


def _banker_here(run: TurnRun) -> bool:
    slug = banker()
    body = bodies.get(slug) if slug else None
    return bool(body and slug != run.slug and body.place == "bank" and body.status == "awake")


async def check_savings(ctx: RunContext[TurnRun]) -> str:
    """See your savings at the Bank, and any Bank loan you owe. Savings cannot be stolen."""
    slug = ctx.deps.slug
    owed = sum(x["amount"] - x["repaid"] for x in bank.loans_of(slug))
    debt = f" You owe the Bank €{owed}." if owed else ""
    return f"You have €{bank.savings().get(slug, 0)} saved at the Bank.{debt}"


async def deposit(ctx: RunContext[TurnRun], amount: int) -> str:
    """Put cash into the Bank, where nobody can steal it. Savings earn a little interest.

    Args:
        amount: How many euros to save.
    """
    run = ctx.deps
    saved = bank.deposit(run.slug, amount)
    events.record(run, "deposited", f"{_first(run.slug)} made a deposit at the Bank.")
    return f"Saved. You have €{saved} at the Bank."


async def withdraw(ctx: RunContext[TurnRun], amount: int) -> str:
    """Take cash out of your Bank savings.

    Args:
        amount: How many euros to take out.
    """
    total = bank.withdraw(ctx.deps.slug, amount)
    return f"You take out €{amount}. You carry €{total}."


async def apply_for_loan(ctx: RunContext[TurnRun], amount: int, days: int) -> str:
    """Ask the Bank for a loan (€10 up to the Bank's limit, 1 to 7 days, interest added).

    Args:
        amount: How many euros you want.
        days: How many days until you must repay.
    """
    run = ctx.deps
    rate = econ_rules.get()["loan_interest"]
    if _banker_here(run):
        bank_requests.request(run.slug, amount, days, run.round)
        events.record(
            run,
            "loan_requested",
            f"{_first(run.slug)} asked the Bank for a loan.",
            target=banker(),
            data={"amount": amount, "days": days},
        )
        return f"Your request is with {_first(banker())}, who decides. Interest is {rate}%."
    why = bank.rule_allows(run.slug, amount, run.round)
    if why:
        raise Refused(f"The Bank's rule refuses: {why}.")
    loan = bank.make_loan(run.slug, amount, days, run.round)
    events.record(
        run,
        "borrowed",
        f"{_first(run.slug)} took a loan from the Bank.",
        data={"loan": loan, "amount": amount},
    )
    return (
        f"Approved by rule. You receive €{amount} and owe €{round(amount * (1 + rate / 100))}"
        f" within {days} days (loan #{loan})."
    )


async def loan_requests(ctx: RunContext[TurnRun]) -> str:
    """As the banker: see waiting loan requests, with each applicant's cash, savings and debts."""
    lines = []
    for r in bank_requests.requests():
        body = bodies.get(r["slug"])
        why = bank.rule_allows(r["slug"], r["amount"], ctx.deps.round)
        known = get_relationship_manager().repute_words(ctx.deps.slug, r["slug"])
        lines.append(
            f"- {body.name if body else r['slug']}: €{r['amount']} for {r['days']} days."
            f" Cash €{body.credits if body else 0}, saved "
            f"€{bank.savings().get(r['slug'], 0)}. The rule says: "
            f"{'yes' if why is None else 'no, ' + why}."
            + (f" You know them as {known}." if known else "")
        )
    return "\n".join(lines) or "No loan requests are waiting."


async def approve_loan(ctx: RunContext[TurnRun], villager: str) -> str:
    """As the banker: approve a waiting loan request. You earn a small fee.

    Args:
        villager: Whose request.
    """
    run = ctx.deps
    slug = agents.slug_for(villager) or ""
    loan, found = bank_requests.approve(slug, run.round)
    accounts.pay(accounts.BANK, run.slug, BANKER_FEE, "The banker's fee")  # out of interest
    events.record(
        run,
        "loan_approved",
        f"{_first(run.slug)} approved a Bank loan for {_first(slug)}.",
        target=slug,
        data={"loan": loan, "deed": "helped"},
    )
    return (
        f"Approved: {_first(slug)} receives €{found['amount']} (loan #{loan}). Fee €{BANKER_FEE}."
    )


async def refuse_loan(ctx: RunContext[TurnRun], villager: str, reason: str) -> str:
    """As the banker: refuse a waiting loan request.

    Args:
        villager: Whose request.
        reason: Why, in a few words (they are told).
    """
    run = ctx.deps
    slug = agents.slug_for(villager) or ""
    bank_requests.refuse(slug)
    events.record(
        run,
        "loan_refused",
        f"{_first(run.slug)} refused {_first(slug)} a Bank loan: {reason.strip()}",
        target=slug,
    )
    return f"Refused. {_first(slug)} will be told."


_BANKER = frozenset({"banker"})
TOOLS = (
    ToolDef(check_savings, tier="place", places=_BANK, minutes=1),
    ToolDef(deposit, tier="place", places=_BANK, minutes=5),
    ToolDef(withdraw, tier="place", places=_BANK, minutes=5),
    ToolDef(apply_for_loan, tier="place", places=_BANK, minutes=10),
    ToolDef(loan_requests, tier="place", places=_BANK, needs=_BANKER, minutes=2),
    ToolDef(approve_loan, tier="place", places=_BANK, needs=_BANKER, minutes=5),
    ToolDef(refuse_loan, tier="place", places=_BANK, needs=_BANKER, minutes=5),
)
