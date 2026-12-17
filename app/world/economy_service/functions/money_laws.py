"""The money laws (doc 34 section 5): basic income and the wealth tax each morning, state jobs,
and price caps. Each reads the laws in force of its own kind."""

from __future__ import annotations

from app.foundation.database_service.repositories import bodies, town
from app.world.economy_service.functions import accounts, ledger

__all__ = ["capped", "morning", "state_jobs"]


def state_jobs() -> bool:
    return bool(town.laws_of("state_jobs"))


def capped(item: str, price: int) -> int:
    """The price, no higher than a price cap on ``item`` ("meal" for a Kettle meal)."""
    caps = [int(law["data"]["amount"]) for law in town.laws_of("price_cap")
            if law["data"].get("item") == item]  # fmt: skip
    return min([price, *caps])


def morning() -> dict[str, int]:
    """At 07:00: the Treasury pays the basic income as far as it can, then the wealth tax is
    taken. Returns the totals."""
    living = [b for b in bodies.all_bodies() if not b.is_dead and b.status != "away"]
    paid = taxed = 0
    for law in town.laws_of("basic_income"):
        amount = int(law["data"]["amount"])
        for body in living:
            if ledger.treasury() < amount:
                break
            accounts.pay(accounts.TREASURY, body.slug, amount, "Basic income")
            paid += amount
    for law in town.laws_of("wealth_tax"):
        threshold, percent = int(law["data"]["threshold"]), int(law["data"]["percent"])
        for body in living:
            cash = bodies.get(body.slug).credits
            due = (cash - threshold) * percent // 100
            if due > 0:
                accounts.pay(body.slug, accounts.TREASURY, due, "Wealth tax")
                taxed += due
    return {"basic_income": paid, "wealth_tax": taxed}
