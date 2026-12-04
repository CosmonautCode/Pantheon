"""Facade of the work domain: shifts, skills, care and teaching."""

from __future__ import annotations

from app.foundation.common_service.models.tools import ToolDef
from app.world.work_service.functions import clinic as work_clinic
from app.world.work_service.functions import routine as work_routine
from app.world.work_service.functions import skills as work_skills
from app.world.work_service.functions import tools as work_tools
from app.world.work_service.functions import upkeep as work_upkeep

__all__ = ["WorkManager"]


class WorkManager:
    """Work and skills; stateless."""

    def practise(self, slug: str, skill: str, points: int) -> tuple[int, bool]:
        return work_skills.practise(slug, skill, points)

    def routine(self, slug: str, round_no: int) -> list[str]:
        return work_routine.routine(slug, round_no)

    def workplaces(self) -> dict[str, str]:
        return dict(work_tools.WORKPLACES)

    def tools(self) -> tuple[ToolDef, ...]:
        return work_tools.TOOLS + work_clinic.TOOLS + work_upkeep.TOOLS
