"""Facade of the needs domain: decay, collapse, fading, and the body in words."""

from __future__ import annotations

from app.foundation.common_service.models.tools import ToolDef
from app.foundation.database_service.models import Body
from app.world.needs_service.functions import decay as needs_decay
from app.world.needs_service.functions import describe as needs_describe
from app.world.needs_service.functions import tools as needs_tools

__all__ = ["NeedsManager"]


class NeedsManager:
    """Keeps bodies ticking; stateless."""

    def tick_all(self, round_no: int) -> list[Body]:
        return needs_decay.tick_all(round_no)

    def describe(self, body: Body) -> str:
        return needs_describe.describe(body)

    def urgent(self, body: Body) -> bool:
        return needs_describe.urgent(body)

    def tools(self) -> tuple[ToolDef, ...]:
        return needs_tools.TOOLS
