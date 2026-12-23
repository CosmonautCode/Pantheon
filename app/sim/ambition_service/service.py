"""Facade of the ambition domain: what villagers want, and how near they are."""

from __future__ import annotations

from app.sim.ambition_service.functions import choose as ambition_choose
from app.sim.ambition_service.functions import kinds as ambition_kinds
from app.sim.ambition_service.functions import review as ambition_review

__all__ = ["AmbitionManager"]


class AmbitionManager:
    """Ambitions and small goals; stateless."""

    def kinds(self) -> list[dict]:
        """Every kind, for the agent editor: what its target is and its usual amount."""
        return [{"kind": kind, "target": what, "amount": amount, "about": about}
                for kind, (what, amount, about) in ambition_kinds.KINDS.items()]  # fmt: skip

    def line(self, slug: str) -> str:
        return ambition_review.line(slug)

    def todo(self, slug: str) -> list[str]:
        return ambition_review.todo(slug)

    def clashes(self) -> list[tuple[str, str]]:
        """Pairs who cannot both have what they want most."""
        return ambition_review.clashes()

    def view(self, slug: str) -> list[dict]:
        return ambition_review.view(slug)

    def ask(self, slug: str, round_no: int) -> str:
        """What tonight's diary request adds, so a villager can choose."""
        return ambition_choose.ask(slug, round_no)

    def take(self, slug: str, text: str, round_no: int) -> str:
        """Read a choice out of the diary entry. Returns the entry without it."""
        return ambition_choose.take(slug, text, round_no)

    def settle(self, slug: str, round_no: int) -> None:
        ambition_choose.settle(slug, round_no)

    async def on_round(self, round_no: int) -> None:
        await ambition_review.on_round(round_no)
