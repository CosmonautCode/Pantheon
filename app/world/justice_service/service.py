"""Facade of the justice domain: complaints, statements, the Warden, detention."""

from __future__ import annotations

from app.foundation.common_service.models.tools import ToolDef
from app.world.justice_service.functions import curfew as justice_curfew
from app.world.justice_service.functions import enforcement as justice_enforcement
from app.world.justice_service.functions import tools as justice_tools
from app.world.justice_service.functions import warden as justice_warden

__all__ = ["JusticeManager"]


class JusticeManager:
    """Courts of the village; stateless."""

    async def on_round(self, round_no: int) -> None:
        justice_curfew.on_round(round_no)  # doc 34: caught before the charges are filed
        justice_enforcement.on_round(round_no)
        justice_warden.rule_due(round_no)

    def todo(self, slug: str) -> list[str]:
        return justice_enforcement.todo(slug)

    def overturn(self, complaint_id: int, round_no: int) -> str:
        return justice_warden.overturn(complaint_id, round_no)

    def tools(self) -> tuple[ToolDef, ...]:
        return justice_tools.TOOLS
