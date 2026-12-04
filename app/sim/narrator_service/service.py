"""Facade of the narrator domain: the Overseer and the system characters."""

from __future__ import annotations

from app.foundation.common_service.models.tools import ToolDef
from app.sim.narrator_service.functions import night as narrator_night
from app.sim.narrator_service.functions import overseer as narrator_overseer
from app.sim.narrator_service.functions import press as narrator_press
from app.sim.narrator_service.functions import printer as narrator_printer
from app.sim.narrator_service.functions import terminal as narrator_terminal

__all__ = ["NarratorManager"]


class NarratorManager:
    """Speaks for the world; stateless."""

    def overseer_message(self, slug: str | None, text: str) -> int:
        return narrator_overseer.message(slug, text)

    def world_event(self, kind: str, text: str) -> int:
        return narrator_overseer.world_event(kind, text)

    def tools(self) -> tuple[ToolDef, ...]:
        return narrator_terminal.TOOLS + narrator_press.TOOLS

    async def on_round(self, round_no: int) -> None:
        """The Printer at 07:00, the night work at 02:00."""
        await narrator_printer.print_due(round_no)
        await narrator_night.night_due(round_no)
