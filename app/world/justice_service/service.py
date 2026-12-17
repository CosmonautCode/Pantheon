"""Facade of the justice domain: complaints, statements, the Warden, detention."""

from __future__ import annotations

from app.foundation.common_service.models.tools import ToolDef, TurnRun
from app.world.justice_service.functions import arrest as justice_arrest
from app.world.justice_service.functions import curfew as justice_curfew
from app.world.justice_service.functions import tools as justice_tools
from app.world.justice_service.functions import warden as justice_warden
from app.world.justice_service.functions import witness as justice_witness

__all__ = ["JusticeManager"]


class JusticeManager:
    """Courts of the village; stateless."""

    async def on_round(self, round_no: int) -> None:
        justice_curfew.on_round(round_no)  # doc 34: caught before the crimes are noted
        justice_witness.on_round(round_no)  # doc 35: crimes are seen and reported, not charged
        justice_warden.rule_due(round_no)  # only cases whose suspect is arrested

    def todo(self, slug: str) -> list[str]:
        return justice_arrest.todo(slug) + justice_witness.todo(slug)

    def flags(self, run: TurnRun) -> set[str]:
        return justice_arrest.flags(run)

    def overturn(self, complaint_id: int, round_no: int) -> str:
        return justice_warden.overturn(complaint_id, round_no)

    def tools(self) -> tuple[ToolDef, ...]:
        return justice_tools.TOOLS + justice_arrest.TOOLS
