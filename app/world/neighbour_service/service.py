"""Facade of the neighbour domain: the other island, its letters and the treaties with it."""

from __future__ import annotations

from typing import Any

from app.foundation.common_service.models.tools import ToolDef, TurnRun
from app.world.neighbour_service.functions import days as neighbour_days
from app.world.neighbour_service.functions import state as neighbour_state
from app.world.neighbour_service.functions import tools as neighbour_tools
from app.world.neighbour_service.functions import treaties as neighbour_treaties

__all__ = ["NeighbourManager"]


class NeighbourManager:
    """Foreign politics and trade by rules; stateless."""

    async def on_round(self, round_no: int) -> None:
        neighbour_days.on_round(round_no)

    def import_factor(self, round_no: int) -> float:
        """What the other island's tariffs and treaties do to the price of the boat's goods."""
        if not neighbour_state.active():
            return 1.0
        return neighbour_treaties.import_factor(neighbour_state.load(), round_no)

    def export_factor(self, round_no: int) -> float:
        if not neighbour_state.active():
            return 1.0
        return neighbour_treaties.export_factor(neighbour_state.load(), round_no)

    def take_arrivals(self) -> int:
        return neighbour_days.take_arrivals() if neighbour_state.active() else 0

    def contact(self, run: TurnRun, message: str) -> str:
        return neighbour_tools.contact(run, message)

    def view(self, round_no: int) -> dict[str, Any] | None:
        """For the Desk; ``None`` in a world without a neighbour."""
        if not neighbour_state.active():
            return None
        state = neighbour_state.load()
        return {**state, "treaties": list(neighbour_treaties.in_force()),
                "sea_closed": state["closed_until"] > round_no,
                "imports": round(self.import_factor(round_no), 2),
                "exports": round(self.export_factor(round_no), 2)}  # fmt: skip

    def flags(self, run: TurnRun) -> set[str]:
        return neighbour_tools.flags(run)

    def todo(self, slug: str) -> list[str]:
        return neighbour_tools.todo(slug)

    def tools(self) -> tuple[ToolDef, ...]:
        return neighbour_tools.TOOLS
