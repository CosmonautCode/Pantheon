"""Facade of the agent-to-agent domain."""

from __future__ import annotations

from app.foundation.common_service.models.tools import ToolDef, TurnRun
from app.foundation.database_service.models import Body
from app.sim.a2a_service.functions import common as a2a_common
from app.sim.a2a_service.functions import conflict as a2a_conflict
from app.sim.a2a_service.functions import conflict_more as a2a_conflict_more
from app.sim.a2a_service.functions import conversations as a2a_conversations
from app.sim.a2a_service.functions import family as a2a_family
from app.sim.a2a_service.functions import groups as a2a_groups
from app.sim.a2a_service.functions import jobs as a2a_jobs
from app.sim.a2a_service.functions import knowing as a2a_knowing
from app.sim.a2a_service.functions import letters as a2a_letters
from app.sim.a2a_service.functions import loans as a2a_loans
from app.sim.a2a_service.functions import offers as a2a_offers
from app.sim.a2a_service.functions import promises as a2a_promises
from app.sim.a2a_service.functions import repair as a2a_repair
from app.sim.a2a_service.functions import sharing as a2a_sharing
from app.sim.a2a_service.functions import speech as a2a_speech
from app.sim.a2a_service.functions import views as a2a_views

__all__ = ["A2AManager"]


class A2AManager:
    """Agent-to-agent tools and their bookkeeping; stateless."""

    def tools(self) -> tuple[ToolDef, ...]:
        return (
            a2a_speech.TOOLS + a2a_knowing.TOOLS + a2a_offers.TOOLS + a2a_promises.TOOLS
            + a2a_loans.TOOLS + a2a_letters.TOOLS + a2a_repair.TOOLS + a2a_conversations.TOOLS
            + a2a_jobs.TOOLS + a2a_conflict.TOOLS + a2a_conflict_more.TOOLS + a2a_groups.TOOLS
            + a2a_family.TOOLS + a2a_sharing.TOOLS
        )  # fmt: skip

    def flags(self, run: TurnRun) -> set[str]:
        return a2a_views.flags(run) | a2a_family.flags(run) | a2a_sharing.flags(run)

    def todo(self, slug: str) -> list[str]:
        return a2a_family.todo(slug) + a2a_views.todo(slug) + a2a_sharing.todo(slug)

    async def reach(self, run: TurnRun, name: str) -> Body:
        """The villager ``name``, here or walked to. Raises ``Refused`` when out of reach."""
        body = await a2a_common.reach(run, name)
        a2a_common.aim(run, body)
        return body

    def spouse(self, slug: str) -> str | None:
        return a2a_family.spouse(slug)

    async def on_round(self, round_no: int) -> None:
        """Expire offers and settle overdue promises and loans."""
        a2a_offers.expire(round_no)
        a2a_promises.check_due(round_no)
        a2a_loans.check_due(round_no)
        a2a_family.inherit(round_no)

    def conversations_to_play(self) -> list[tuple[int, str, str]]:
        return a2a_conversations.next_up()

    def advance_conversation(self, conversation_id: int) -> None:
        a2a_conversations.advance(conversation_id)
