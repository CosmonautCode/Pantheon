"""Facade of the rumour domain: stories about people, how they travel, what they are used for."""

from __future__ import annotations

from app.foundation.common_service.models.tools import ToolDef, TurnRun
from app.sim.rumour_service.functions import page as rumour_page
from app.sim.rumour_service.functions import spread as rumour_spread
from app.sim.rumour_service.functions import tools as rumour_tools

__all__ = ["RumourManager"]


class RumourManager:
    """Rumours and secrets; stateless."""

    def page(self) -> dict:
        return rumour_page.page()

    def leak(self, round_no: int) -> str | None:
        """Someone new learns a secret. Returns who, or ``None`` when there is none to learn."""
        return rumour_spread.leak(round_no)

    def todo(self, slug: str) -> list[str]:
        return rumour_tools.todo(slug)

    def flags(self, run: TurnRun) -> set[str]:
        return rumour_tools.flags(run)

    async def on_round(self, round_no: int) -> None:
        rumour_spread.on_round(round_no)
        rumour_tools.on_round(round_no)

    def tools(self) -> tuple[ToolDef, ...]:
        return rumour_tools.TOOLS
