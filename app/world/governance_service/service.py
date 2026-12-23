"""Facade of the governance domain: proposals, votes, laws, offices, the Clerk."""

from __future__ import annotations

from app.foundation.common_service.models.tools import ToolDef, TurnRun
from app.foundation.database_service.models import Body
from app.world.governance_service.functions import ads as gov_ads
from app.world.governance_service.functions import briefing as gov_briefing
from app.world.governance_service.functions import budget as gov_budget
from app.world.governance_service.functions import campaign as gov_campaign
from app.world.governance_service.functions import clerk as gov_clerk
from app.world.governance_service.functions import council as gov_council
from app.world.governance_service.functions import elections as gov_elections
from app.world.governance_service.functions import engineer as gov_engineer
from app.world.governance_service.functions import founding as gov_founding
from app.world.governance_service.functions import grants as gov_grants
from app.world.governance_service.functions import issues as gov_issues
from app.world.governance_service.functions import laws as gov_laws
from app.world.governance_service.functions import mayor as gov_mayor
from app.world.governance_service.functions import mayor_desk as gov_mayor_desk
from app.world.governance_service.functions import nation as gov_nation
from app.world.governance_service.functions import presets as gov_presets
from app.world.governance_service.functions import public_jobs as gov_public_jobs
from app.world.governance_service.functions import public_notice as gov_public_notice
from app.world.governance_service.functions import regime as gov_regime
from app.world.governance_service.functions import requests as gov_requests
from app.world.governance_service.functions import seats as gov_seats
from app.world.governance_service.functions import tools as gov_tools
from app.world.governance_service.functions import unrest as gov_unrest
from app.world.governance_service.functions import vote_rules as gov_vote_rules
from app.world.village_service import get_village_manager

__all__ = ["GovernanceManager"]


class GovernanceManager:
    """The village's self-rule; stateless."""

    def settle(self, round_no: int) -> list[int]:
        return gov_clerk.settle(round_no)

    def found(self, round_no: int) -> None:
        """Put the chosen starting government in place (once per world)."""
        gov_founding.seed(round_no)

    async def on_round(self, round_no: int) -> None:
        gov_clerk.settle(round_no)
        gov_requests.lapse(round_no)
        gov_seats.settle(round_no)
        gov_clerk.announce(round_no)
        gov_public_notice.post(round_no)
        gov_founding.seed(round_no)
        gov_seats.seat_late(round_no)  # an older save gets its constable
        gov_elections.on_round(round_no, gov_regime.get())
        gov_campaign.on_round(round_no)  # plan 39
        gov_issues.on_round(round_no)
        gov_unrest.on_round(round_no)
        gov_mayor_desk.on_round(round_no, gov_regime.get())
        gov_public_jobs.expire(round_no)

    def pay_repair(self, slug: str, place: str, name: str, round_no: int) -> str:
        """Pay ``slug`` a public repair job for ``place``; the text to add ("" if none)."""
        return gov_public_jobs.pay_repair(slug, place, name, round_no)

    def governor_briefing(self, slug: str) -> list[str]:
        """What the governor is told about the office in their own prompt (empty for others)."""
        return gov_briefing.governor_lines(slug)

    def politics(self, round_no: int) -> dict:
        return {
            "regime": gov_regime.get(),
            "style": get_village_manager().government_style(),  # what the banners show
            "council": gov_council.members(),
            "council_items": gov_council.pending(),
            "council_record": gov_council.record(),
            "election": gov_elections.current(),
            "issue": gov_issues.current(),
            "term_end": gov_elections.term_end(),
            "budget": gov_budget.current(round_no),
        }

    def protested(self, event: dict, there: list[Body], round_no: int) -> str:
        """A protest is over. Returns a line of news."""
        return gov_unrest.protested(event, there, round_no)

    def election_poll(self, round_no: int) -> str:
        return gov_campaign.poll(round_no)

    def treasury_notice(self, round_no: int) -> str:
        return gov_public_notice.treasury_notice(round_no)

    def todo(self, slug: str) -> list[str]:
        round_no = gov_vote_rules.current_round()
        return (gov_issues.todo(slug) + gov_mayor_desk.todo(slug, round_no)
                + gov_elections.todo(slug, round_no)
                + gov_council.todo(slug) + gov_clerk.open_votes(slug, round_no)
                + gov_clerk.my_votes(slug)
                + gov_ads.todo(slug, round_no) + gov_engineer.todo(slug)
                + gov_requests.todo(slug) + gov_grants.todo(slug))  # fmt: skip

    def presets(self) -> dict:
        """Doc 34: the government presets, the law kinds and the actions, for the setup page."""
        return gov_presets.catalogue()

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
        if run.slug in gov_council.members():
            found.add("councillor")
        return (found | gov_regime.flags(run) | gov_engineer.flags(run)
                | gov_issues.flags(run) | gov_requests.flags(run))  # fmt: skip

    def vote_rules(self) -> dict:
        return gov_vote_rules.get()

    def set_vote_rules(self, **rules) -> dict:
        return gov_vote_rules.set_rules(**rules)

    def tools(self) -> tuple[ToolDef, ...]:
        return (
            gov_tools.TOOLS + gov_mayor.TOOLS + gov_public_jobs.TOOLS + gov_ads.TOOLS
            + gov_council.TOOLS + gov_elections.TOOLS + gov_regime.TOOLS + gov_engineer.TOOLS
            + gov_issues.TOOLS + gov_requests.TOOLS + gov_grants.TOOLS
        )  # fmt: skip

    def engineer(self) -> str | None:
        """The island engineer (a job, not a seat), or None."""
        return gov_engineer.holder()
