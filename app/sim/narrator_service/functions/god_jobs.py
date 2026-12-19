"""The Overseer gives a villager a job, or takes it away (plan 37)."""

from __future__ import annotations

from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import Refused
from app.foundation.database_service.repositories import events
from app.world.work_service import get_work_manager

__all__ = ["ACTIONS", "set_job"]

ACTIONS = ("set_job",)
NO_JOB = "none"


def set_job(round_no: int, agent: str | None, place: str, message: str) -> int:
    """Put ``agent`` to work at ``place`` (keeper when vacant, else staff), or end their job when
    ``place`` is "none". Returns the event's id. Raises ``ValueError``."""
    if not agent or agent not in agents.slugs():
        raise ValueError("choose one villager")
    work = get_work_manager()
    try:
        if place == NO_JOB:
            work.leave_job(agent, round_no)
        else:
            work.assign_job(agent, place, round_no, "fate chose them")
    except Refused as err:
        raise ValueError(str(err)) from err
    if message:
        return events.append(round_no, "overseer_job", actor="overseer", text=message,
                             data={"reach": "village"})  # fmt: skip
    return int(events.latest(1)[0]["id"])
