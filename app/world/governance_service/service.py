"""Facade of the governance domain: proposals, votes, laws, offices, the Clerk."""

from __future__ import annotations

from app.foundation.common_service.models.tools import ToolDef, TurnRun
from app.world.governance_service.functions import clerk as gov_clerk
from app.world.governance_service.functions import laws as gov_laws
from app.world.governance_service.functions import mayor as gov_mayor
from app.world.governance_service.functions import nation as gov_nation
from app.world.governance_service.functions import tools as gov_tools
from app.world.governance_service.functions import vote_rules as gov_vote_rules

__all__ = ["GovernanceManager"]


class GovernanceManager:
    """The village's self-rule; stateless."""

    def settle(self, round_no: int) -> list[int]:
        return gov_clerk.settle(round_no)

    async def on_round(self, round_no: int) -> None:
        gov_clerk.settle(round_no)
        gov_clerk.announce(round_no)

    def todo(self, slug: str) -> list[str]:
        return gov_clerk.open_votes(slug, gov_vote_rules.current_round())

    def laws_text(self) -> list[str]:
        return gov_nation.laws_lines() + gov_laws.laws_text()

    def nation(self) -> dict:
        return gov_nation.get()

    def tax_rate(self) -> int:
        return int(gov_nation.get()["tax_rate"])

    def closed_places(self) -> set[str]:
        return gov_laws.closed_places()

    def banned(self, slug: str) -> set[str]:
        return gov_laws.banned(slug)

    def flags(self, run: TurnRun) -> set[str]:
        found = {f"office:{office}" for office in gov_laws.offices_of(run.slug)}
        if run.place == "town_hall" or (gov_vote_rules.get()["vote_anywhere"]
                                        and gov_clerk.open_votes(run.slug)):  # fmt: skip
            found.add("ballot")
        return found

    def vote_rules(self) -> dict:
        return gov_vote_rules.get()

    def set_vote_rules(self, **rules) -> dict:
        return gov_vote_rules.set_rules(**rules)

    def tools(self) -> tuple[ToolDef, ...]:
        return gov_tools.TOOLS + gov_mayor.TOOLS
