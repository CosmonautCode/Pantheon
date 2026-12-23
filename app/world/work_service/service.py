"""Facade of the work domain: shifts, skills, care and teaching."""

from __future__ import annotations

from app.foundation.common_service.models.tools import ToolDef
from app.foundation.database_service.models import Body
from app.foundation.database_service.repositories import items
from app.foundation.database_service.repositories import jobs as jobs_register
from app.world.work_service.functions import blocks as work_blocks
from app.world.work_service.functions import burial as work_burial
from app.world.work_service.functions import clinic as work_clinic
from app.world.work_service.functions import employment as work_employment
from app.world.work_service.functions import job_tools as work_job_tools
from app.world.work_service.functions import jobs as work_jobs
from app.world.work_service.functions import learning as work_learning
from app.world.work_service.functions import routine as work_routine
from app.world.work_service.functions import shift as work_shift
from app.world.work_service.functions import skills as work_skills
from app.world.work_service.functions import staff_pay as work_staff_pay
from app.world.work_service.functions import tools as work_tools
from app.world.work_service.functions import trips as work_trips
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

    def seed_jobs(self, round_no: int) -> None:
        """Plan 37: everyone starts at their profile's workplace (once per world), and the
        starting contracts are made."""
        work_jobs.seed(round_no)
        work_employment.seed_starting_contracts()

    def job_places(self) -> tuple[str, ...]:
        """Every kind of place a villager can work at (the agent editor's Workplace list)."""
        return tuple(work_shift.JOBS)

    def keeper_of(self, place: str) -> str | None:
        return jobs_register.keeper_of(place)

    def assign_job(self, slug: str, place: str, round_no: int, how: str) -> str:
        """Give ``slug`` the job at ``place``: keeper when vacant, else staff. Raises
        ``Refused``."""
        return work_jobs.assign(slug, place, round_no, how)

    def leave_job(self, slug: str, round_no: int) -> dict:
        return work_jobs.quit(slug, round_no)

    def flags(self, run) -> set[str]:
        golfer = {"golfer"} if items.count(run.slug, "golf_club") else set()  # lessons need a club
        return (golfer | work_burial.flags(run) | work_upkeep.flags(run)
                | work_job_tools.flags(run) | work_trips.flags(run))  # fmt: skip

    def payday(self, round_no: int, pay, shifts_at) -> list[str]:
        return (work_employment.payday(round_no, pay, shifts_at)
                + work_staff_pay.payday(round_no, pay, shifts_at))  # fmt: skip

    def todo(self, slug: str) -> list[str]:
        return (work_job_tools.todo(slug) + work_employment.todo(slug)
                + work_burial.todo(slug))  # fmt: skip

    def workplaces(self) -> dict[str, str]:
        """Everyone with a job: ``{slug: place}`` (keepers and staff)."""
        return {slug: job["place"] for slug, job in jobs_register.holders().items()}

    def tools(self) -> tuple[ToolDef, ...]:
        return (work_tools.TOOLS + work_clinic.TOOLS + work_upkeep.TOOLS + work_employment.TOOLS
                + work_burial.TOOLS + work_blocks.TOOLS + work_job_tools.TOOLS
                + work_trips.TOOLS)  # fmt: skip

    # --- Work blocks (doc 34, O11) ---------------------------------------------------------

    async def on_round(self, round_no: int) -> None:
        work_jobs.sweep(round_no)  # plan 37: the gone leave their jobs; vacancies are filled
        work_job_tools.announce(round_no)
        work_blocks.on_round(round_no)
        work_trips.on_round(round_no)  # plan 39: boats come home, the lost are found or not
        work_learning.on_round(round_no)  # doc 36: work, cooking, trading ... teach their skill

    def working(self, round_no: int) -> set[str]:
        """Who worked a block shift this round, or is out at sea: they take no turn."""
        return work_blocks.working(round_no) | work_trips.at_sea(round_no)

    def work_block(self, slug: str) -> dict | None:
        return work_blocks.active(slug)
