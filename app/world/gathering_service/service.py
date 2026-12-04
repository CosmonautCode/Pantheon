"""Facade of the gathering domain: village events and joint projects."""

from __future__ import annotations

from app.foundation.common_service.models.tools import ToolDef
from app.world.gathering_service.functions import hold as gathering_hold
from app.world.gathering_service.functions import tools as gathering_tools

__all__ = ["GatheringManager"]


class GatheringManager:
    """Events and projects; stateless."""

    def starting(self, round_no: int) -> list[dict]:
        return gathering_hold.starting(round_no)

    def hold(self, event: dict, round_no: int) -> None:
        gathering_hold.hold(event, round_no)

    def tools(self) -> tuple[ToolDef, ...]:
        return gathering_tools.TOOLS
