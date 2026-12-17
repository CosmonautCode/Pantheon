"""Money in the model: villagers' cash, the Treasury, the Bank and the Mainland.

``pay`` is the one way money moves (a payer never goes below zero, the Mainland has no limit).
``sale`` adds the nation's tax on the seller's takings, as ``accounts.sale`` does in the game:
by default the tax is rounded on each sale, so a €3 meal at 10% pays nothing.
"""

from __future__ import annotations

from collections import Counter

__all__ = ["BANK", "MAINLAND", "TREASURY", "Ledger"]

TREASURY, BANK, MAINLAND = "treasury", "bank", "mainland"


class Ledger:
    def __init__(self, villagers: dict, treasury: int, bank: int, tax_rate: int, tax_fix: bool):
        self.villagers = villagers
        self.funds = {TREASURY: float(treasury), BANK: float(bank), MAINLAND: 0.0}
        self.tax_rate = tax_rate
        self.tax_fix = tax_fix
        self.tax_due: Counter = Counter()  # tax_fix: exact tax owed, settled each night
        self.flows: Counter = Counter()

    def balance(self, who: str) -> float:
        return self.villagers[who].cash if who in self.villagers else self.funds[who]

    def _add(self, who: str, amount: float) -> None:
        if who in self.villagers:
            self.villagers[who].cash += amount
        else:
            self.funds[who] += amount

    def pay(self, payer: str, payee: str, amount: float) -> float:
        """Moves up to ``amount``. Returns what moved."""
        if payer == payee or amount <= 0:
            return 0.0
        moved = amount if payer == MAINLAND else min(amount, max(0.0, self.balance(payer)))
        self._add(payer, -moved)
        self._add(payee, moved)
        return moved

    def can_pay(self, who: str, amount: float) -> bool:
        return who == MAINLAND or self.balance(who) >= amount

    def sale(self, buyer: str, seller: str, amount: float) -> float:
        """The buyer pays the seller in full, then the seller's tax goes to the Treasury."""
        paid = self.pay(buyer, seller, amount)
        if seller not in self.villagers or not paid:
            return paid
        if self.tax_fix:
            self.tax_due[seller] += paid * self.tax_rate / 100
        else:
            tax = round(paid * self.tax_rate / 100)
            self.flows["tax"] += self.pay(seller, TREASURY, tax)
        return paid

    def settle_tax(self) -> None:
        for seller, owed in self.tax_due.items():
            self.flows["tax"] += self.pay(seller, TREASURY, round(owed))
        self.tax_due.clear()
