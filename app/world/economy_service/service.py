"""Facade of the economy domain: credits, the Treasury, buying food and care."""

from __future__ import annotations

from app.foundation.common_service.models.tools import ToolDef
from app.world.economy_service.functions import ledger as economy_ledger
from app.world.economy_service.functions import tools as economy_tools

__all__ = ["EconomyManager"]


class EconomyManager:
    """Moves credits; stateless."""

    def spend(self, slug: str, amount: int, what: str) -> int:
        return economy_ledger.spend(slug, amount, what)

    def earn(self, slug: str, amount: int) -> int:
        return economy_ledger.earn(slug, amount)

    def transfer(self, payer: str, payee: str, amount: int, what: str) -> int:
        return economy_ledger.transfer(payer, payee, amount, what)

    def treasury(self) -> int:
        return economy_ledger.treasury()

    def treasury_add(self, amount: int) -> int:
        return economy_ledger.treasury_add(amount)

    def tools(self) -> tuple[ToolDef, ...]:
        return economy_tools.TOOLS
