"""Taking, leaving and filling jobs (plan 37), and what villagers are told about vacancies.

- ``take_over``: at a vacant shop or producer, anyone without a law against it keeps it.
- ``resign_job``: give up one's job for good, with a reason; a keeper's place becomes vacant.
  The name and the reason keep it apart from stopping work for the day.
- ``apply_for_job``: at the Government Hall, with no governor, a public post vacant for a day
  goes to whoever asks first.
- ``assign_job`` (the governor): fill a public post; under a dictatorship or state jobs, any.
"""

from __future__ import annotations

import json

from pydantic_ai import RunContext

from app.foundation.common_service import agents, village_time
from app.foundation.common_service.models.tools import REGULAR_ONLY, Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import events, town, world_state
from app.foundation.database_service.repositories import jobs as register
from app.world.map_service import get_map_manager
from app.world.village_service import get_village_manager
from app.world.work_service.functions import employment, jobs, shift

__all__ = [
    "APPLY_AFTER", "TOOLS", "announce", "apply_for_job", "assign_job", "flags", "resign_job",
    "take_over", "todo",
]  # fmt: skip

APPLY_AFTER = 24  # hours a public post stays vacant before anyone may apply for it
_ANY_POST = frozenset({"dictatorship", "communism"})
_MAYOR, _EMPLOYED = frozenset({"office:mayor"}), frozenset({"employed"})


def _place(text: str) -> str:
    key = get_map_manager().resolve(text)
    if key is None or key not in shift.JOBS:
        raise Refused(f"There is no workplace called {text}.")
    return key


def _vacant(place: str) -> None:
    keeper = register.keeper_of(place)
    if keeper:
        raise Refused(f"{agents.name_of(keeper)} keeps {jobs.place_name(place)}: it is not vacant.")


async def take_over(ctx: RunContext[TurnRun]) -> str:
    """Take over this workplace, when nobody keeps it: you run it, take its sales and keep what
    its last keeper left on the shelf. Your old job, if any, ends."""
    run = ctx.deps
    _vacant(run.place)
    if jobs.is_public(run.place):
        raise Refused("This is a public post: the governor fills it (or, with no governor, "
                      "apply_for_job at the Government Hall).")  # fmt: skip
    if town.laws_of("state_jobs"):
        raise Refused("Every job is a state job: only the governor assigns them.")
    return jobs.assign(run.slug, run.place, run.round, "they took it over")


async def resign_job(ctx: RunContext[TurnRun], reason: str) -> str:
    """Give up your job FOR GOOD. If you keep the place, it becomes vacant and someone else may
    take it over. This is NOT how to stop work for today: a shift ends by itself, or you can
    simply do something else.

    Args:
        reason: Why you are leaving this job for good.
    """
    run = ctx.deps
    if len(reason.strip()) < 3:
        raise Refused("Say why you resign. To stop working for today, do not resign: just do "
                      "something else.")  # fmt: skip
    job = jobs.quit(run.slug, run.round)
    return f"You no longer work at {jobs.place_name(job['place'])}."


async def apply_for_job(ctx: RunContext[TurnRun], workplace: str) -> str:
    """At the Government Hall: ask the Clerk for a vacant public post (the Clinic, the Watch
    House, the Library, the Graveyard or a public role). Only when there is no governor, and
    only for a post vacant for a day.

    Args:
        workplace: Which post, e.g. "the Clinic".
    """
    run = ctx.deps
    place = _place(workplace)
    _vacant(place)
    if not jobs.is_public(place):
        raise Refused(f"{jobs.place_name(place)} is not a public post: go there and take_over.")
    governor = town.holder("mayor")
    if governor:
        raise Refused(f"Governor {agents.name_of(governor)} fills public posts: ask them.")
    since = register.vacancy_records().get(place, {}).get("since", 0)
    if run.round - int(since) < APPLY_AFTER:
        raise Refused(f"{jobs.place_name(place)} has been vacant less than a day. Ask again later.")
    return jobs.assign(run.slug, place, run.round, "the Clerk gave them the post")


async def assign_job(ctx: RunContext[TurnRun], villager: str, workplace: str) -> str:
    """As governor: give a villager a vacant job. A public post (the Clinic, the Watch House,
    the Library, the Graveyard, a public role) at any time; under a dictatorship or with every
    job a state job, any workplace.

    Args:
        villager: Who gets the job.
        workplace: Where, e.g. "the Kettle".
    """
    run = ctx.deps
    slug, place = agents.slug_for(villager), _place(workplace)
    if slug is None:
        raise Refused(f"There is nobody called {villager}.")
    _vacant(place)
    style = get_village_manager().government_style()
    if not jobs.is_public(place) and style not in _ANY_POST:
        raise Refused(f"{jobs.place_name(place)} is not a public post: whoever wants it takes it "
                      "over there.")  # fmt: skip
    return jobs.assign(slug, place, run.round, f"Governor {agents.name_of(run.slug)} chose them")


def flags(run: TurnRun) -> set[str]:
    return {"employed"} if register.job_of(run.slug) else set()


def _listed(places: list[str]) -> str:
    return ", ".join(jobs.place_name(p) + (" (public)" if jobs.is_public(p) else "")
                     for p in places[:5])  # fmt: skip


def todo(slug: str) -> list[str]:
    """The governor sees the posts to fill. Someone who lost a job, or whose own trade was
    taken, sees the vacancies (a villager meant to be jobless, like Cyrus, is not nagged)."""
    if agents.is_player(slug) or not register.active(slug):
        return []
    found = jobs.vacancies(public_only=True)
    lines = []
    if town.holder("mayor") == slug and found:
        lines.append(f"Vacant jobs: {_listed(found)}. Fill public posts with assign_job.")
    wanted = slug in register.left_jobs() or bool(agents.profile(slug).workplace)
    if wanted and not register.job_of(slug) and not employment.contracts_of(slug) and found:
        lines.append(f"You have no job. Vacant now: {_listed(found)}. Take over a vacant shop "
                     "or farm there (take_over); the governor fills public posts.")  # fmt: skip
    return lines


def announce(round_no: int) -> None:
    """08:00: the Clerk names the jobs with no keeper, when the list has changed."""
    if village_time.hour_of(round_no) != 8:
        return
    found = jobs.vacancies(public_only=True)
    if json.dumps(found) == (world_state.get("jobs_announced") or "[]"):
        return
    world_state.set_value("jobs_announced", json.dumps(found))
    if not found:
        return
    text = (f"The Clerk lists the jobs nobody keeps: {_listed(found)}. The governor fills public "
            "posts; anyone may take over the others there.")  # fmt: skip
    events.append(round_no, "clerk_notice", actor="clerk", place="town_hall", text=text,
                  data={"reach": "village"})  # fmt: skip


_JOB_PLACES = frozenset(shift.JOBS)
TOOLS = (
    ToolDef(take_over, tier="place", places=_JOB_PLACES, minutes=10, kinds=REGULAR_ONLY),
    ToolDef(resign_job, tier="situational", needs=_EMPLOYED, minutes=2, kinds=REGULAR_ONLY),
    ToolDef(
        apply_for_job, tier="place", places=frozenset({"town_hall"}), minutes=10, kinds=REGULAR_ONLY
    ),
    ToolDef(assign_job, tier="situational", needs=_MAYOR, minutes=5),
)
