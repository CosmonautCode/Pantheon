"""Facade of the work domain: shifts, skills, care and teaching."""

from __future__ import annotations

from app.foundation.common_service.models.tools import ToolDef
from app.foundation.database_service.repositories import items
from app.world.work_service.functions import burial as work_burial
from app.world.work_service.functions import clinic as work_clinic
from app.world.work_service.functions import employment as work_employment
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
        return work_routine.routine(slug, round_no)

    def set_owners(self, workplaces: dict[str, str]) -> None:
        work_employment.set_owners(workplaces)
        work_employment.seed_starting_contracts()

    def flags(self, run) -> set[str]:
        golfer = {"golfer"} if items.count(run.slug, "golf_club") else set()  # lessons need a club
        return golfer | work_burial.flags(run)

    def payday(self, round_no: int, pay, shifts_at) -> list[str]:
        return work_employment.payday(round_no, pay, shifts_at)

    def todo(self, slug: str) -> list[str]:
        return work_employment.todo(slug) + work_burial.todo(slug)

    def workplaces(self) -> dict[str, str]:
        return dict(work_tools.WORKPLACES)

    def tools(self) -> tuple[ToolDef, ...]:
        return (work_tools.TOOLS + work_clinic.TOOLS + work_upkeep.TOOLS + work_employment.TOOLS
                + work_burial.TOOLS)  # fmt: skip
