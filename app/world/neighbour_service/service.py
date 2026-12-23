"""Facade of the diplomacy domain: Malden and Altis, their letters, the treaties with them, and what
they do to our prices and to Altis's help."""

from __future__ import annotations

from typing import Any

from app.foundation.common_service.models.tools import ToolDef, TurnRun
from app.world.neighbour_service.functions import altis as neighbour_altis
from app.world.neighbour_service.functions import arms as neighbour_arms
from app.world.neighbour_service.functions import days as neighbour_days
from app.world.neighbour_service.functions import levels as neighbour_levels
from app.world.neighbour_service.functions import state as neighbour_state
from app.world.neighbour_service.functions import tools as neighbour_tools
from app.world.neighbour_service.functions import treaties as neighbour_treaties

__all__ = ["NeighbourManager"]


class NeighbourManager:
    """Foreign politics and trade by rules; stateless."""

    async def on_round(self, round_no: int) -> None:
        neighbour_days.on_round(round_no)

    def import_factor(self, round_no: int, food: bool = False) -> float:
        """What Malden's tariffs and treaties and Altis's events and treaty do to the price of the
        boat's goods (``food``: a good harvest in Altis makes food cheaper)."""
        if not neighbour_state.active():
            return 1.0
        malden = neighbour_treaties.import_factor(neighbour_state.load(), round_no)
        return malden * neighbour_altis.import_factor(neighbour_state.load("altis"), round_no, food)

    def export_factor(self, round_no: int) -> float:
        if not neighbour_state.active():
            return 1.0
        malden = neighbour_treaties.export_factor(neighbour_state.load(), round_no)
        return malden * neighbour_altis.export_factor(neighbour_state.load("altis"), round_no)

    def aid_terms(self, kind: str, round_no: int, usual_hours: int) -> tuple[float, int]:
        """Altis's help of ``kind``: (share of the usual price, hours until it lands)."""
        if not neighbour_state.active():
            return 1.0, usual_hours
        return neighbour_altis.aid_terms(neighbour_state.load("altis"), kind, round_no)

    def aid_paid(self, cost: int) -> None:
        """We paid for Altis's help: a flight more, and a little more regard."""
        neighbour_altis.paid(cost)

    def take_arrivals(self) -> int:
        return neighbour_days.take_arrivals() if neighbour_state.active() else 0

    def contact(self, run: TurnRun, message: str) -> str:
        return neighbour_tools.contact(run, message)

    def view(self, round_no: int) -> list[dict[str, Any]] | None:
        """For the Diplomacy tab, one card a nation; ``None`` in a world without them."""
        if not neighbour_state.active():
            return None
        found = []
        for nation in neighbour_state.NATIONS:
            state = neighbour_state.load(nation)
            found.append({**state, "level": neighbour_levels.level_of(state["regard"]),
                          "treaties": list(neighbour_treaties.in_force(nation))})  # fmt: skip
        malden = found[0]
        malden.update(sea_closed=malden["closed_until"] > round_no,
                      imports=round(neighbour_treaties.import_factor(malden, round_no), 2),
                      exports=round(neighbour_treaties.export_factor(malden, round_no), 2))
        altis = found[1]
        share, hours = neighbour_altis.aid_terms(altis, "", round_no)
        altis.update(aid_share=round(share, 2), aid_hours=hours,
                     on=sorted(k for k, until in altis["events"].items() if until > round_no))
        return found

    def flags(self, run: TurnRun) -> set[str]:
        return neighbour_tools.flags(run)

    def todo(self, slug: str) -> list[str]:
        return neighbour_tools.todo(slug) + neighbour_arms.todo(slug)

    def tools(self) -> tuple[ToolDef, ...]:
        return neighbour_tools.TOOLS + neighbour_arms.TOOLS
