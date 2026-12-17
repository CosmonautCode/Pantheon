"""Facade of the work domain: shifts, skills, care and teaching."""

from __future__ import annotations

from app.foundation.common_service.models.tools import ToolDef
from app.foundation.database_service.models import Body
from app.foundation.database_service.repositories import items
from app.world.work_service.functions import blocks as work_blocks
from app.world.work_service.functions import burial as work_burial
from app.world.work_service.functions import clinic as work_clinic
from app.world.work_service.functions import employment as work_employment
from app.world.work_service.functions import learning as work_learning
from app.world.work_service.functions import routine as work_routine
from app.world.work_service.functions import skills as work_skills
from app.world.work_service.functions import tools as work_tools
from app.world.work_service.functions import upkeep as work_upkeep

__all__ = ["WorkManager"]


class WorkManager:
    """Work and skills; stateless."""

    def skills(self) -> tuple[str, ...]:
        """Every skill an agent can have."""
        return work_skills.SKILLS

    def practise(self, slug: str, skill: str, points: int) -> tuple[int, bool]:
        return work_skills.practise(slug, skill, points)

    def routine(self, slug: str, round_no: int) -> list[str]:
        place = work_routine.workplace(slug)
        return (work_routine.routine(slug, round_no)
                + work_learning.todo(slug, round_no, place))  # fmt: skip

    def describe_skills(self, body: Body) -> str:
        return work_learning.describe(body)

    def set_owners(self, workplaces: dict[str, str]) -> None:
        work_employment.set_owners(workplaces)
        work_employment.seed_starting_contracts()

    def flags(self, run) -> set[str]:
        golfer = {"golfer"} if items.count(run.slug, "golf_club") else set()  # lessons need a club
        return golfer | work_burial.flags(run) | work_upkeep.flags(run)

    def payday(self, round_no: int, pay, shifts_at) -> list[str]:
        return work_employment.payday(round_no, pay, shifts_at)

    def todo(self, slug: str) -> list[str]:
        return work_employment.todo(slug) + work_burial.todo(slug)

    def workplaces(self) -> dict[str, str]:
        return dict(work_tools.WORKPLACES)

    def tools(self) -> tuple[ToolDef, ...]:
        return (work_tools.TOOLS + work_clinic.TOOLS + work_upkeep.TOOLS + work_employment.TOOLS
                + work_burial.TOOLS + work_blocks.TOOLS)  # fmt: skip

    # --- Work blocks (doc 34, O11) ---------------------------------------------------------

    async def on_round(self, round_no: int) -> None:
        work_blocks.on_round(round_no)
        work_learning.on_round(round_no)  # doc 36: work, cooking, trading ... teach their skill

    def working(self, round_no: int) -> set[str]:
        """Who worked a block shift this round: they take no turn."""
        return work_blocks.working(round_no)

    def work_block(self, slug: str) -> dict | None:
        return work_blocks.active(slug)
