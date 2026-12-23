"""The island engineer (the user's role of 2026-12-18, Crash's job). The engineer sees what the
island is missing and what is run down, pushes for new buildings, and may pin a paid repair job
on the Square board for a run-down building. It is a job, not a seat: the engineer is whoever
holds a job titled "engineer"."""

from __future__ import annotations

from pydantic_ai import RunContext

from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import jobs as register
from app.world.construction_service import get_construction_manager
from app.world.economy_service import get_economy_manager
from app.world.governance_service.functions import public_jobs
from app.world.map_service import get_map_manager
from app.world.village_service import get_village_manager

__all__ = [
    "MAX_OPEN", "MAX_PAY", "REPAIR_BELOW", "TOOLS", "flags", "holder", "post_repair_job",
    "survey", "survey_island", "todo",
]  # fmt: skip

REPAIR_BELOW = 80  # a building under this condition (percent) may get a public repair job
MAX_PAY = 25  # euros the engineer may offer for one repair job
MAX_OPEN = 2  # repair jobs the engineer may have on the board at once
_ENGINEER = frozenset({"engineer"})
_LEVERS = ("Your levers: buildable_places, then submit_proposal kind construction at the Town "
           "Hall for what is missing; post_repair_job for a run-down building; repair_place "
           "there yourself; survey_island for the full list.")  # fmt: skip


def holder() -> str | None:
    """The living villager whose job title says engineer, or None."""
    return next((slug for slug, job in sorted(register.holders().items())
                 if "engineer" in str(job.get("title") or "").lower()), None)  # fmt: skip


def flags(run: TurnRun) -> set[str]:
    return set(_ENGINEER) if run.slug == holder() else set()


def survey() -> dict:
    """What is missing, what is being built, and the buildings under ``REPAIR_BELOW``."""
    build, village = get_construction_manager(), get_village_manager()
    kinds = [k for k in build.buildable() if k["key"] != "home"]
    underway = {c["kind"] for c in build.contracts() if c["status"] not in ("done", "cancelled")}
    places = [p for p in get_map_manager().places() if p.kind != "home"]
    worn = sorted((village.condition(p.key), p.name) for p in places
                  if village.condition(p.key) < REPAIR_BELOW)  # fmt: skip
    homes = [p for p in get_map_manager().places() if p.kind == "home"]
    return {
        "missing": [k["name"] for k in kinds if not k["rebuild"] and k["key"] not in underway],
        "ruins": [k["name"] for k in kinds if k["rebuild"] and k["key"] not in underway],
        "underway": sorted(k.replace("_", " ") for k in underway),
        "worn": worn,
        "worn_homes": sorted(
            (village.condition(p.key), p.name)
            for p in homes
            if village.condition(p.key) < REPAIR_BELOW
        ),  # fmt: skip
    }


def _named(found: list[tuple[int, str]]) -> str:
    return ", ".join(f"{name} {cond}%" for cond, name in found) or "nothing"


def todo(slug: str) -> list[str]:
    if slug != holder():
        return []
    s = survey()
    return [
        f"ENGINEER'S DESK: Missing: {', '.join(s['missing'] + s['ruins']) or 'nothing'}. Being "
        f"built: {', '.join(s['underway']) or 'nothing'}. Run down: {_named(s['worn'][:4])}. "
        f"{get_construction_manager().room_text()}",
        _LEVERS,
    ]


async def survey_island(ctx: RunContext[TurnRun]) -> str:
    """As island engineer: list what the island is missing, what is being built, and every
    building and house that needs repair, worst first."""
    s = survey()
    return (
        f"Missing (can be built): {', '.join(s['missing']) or 'nothing'}. Ruins to rebuild: "
        f"{', '.join(s['ruins']) or 'none'}. Being built: {', '.join(s['underway']) or 'nothing'}"
        f". Buildings under {REPAIR_BELOW}%: {_named(s['worn'])}. Houses under {REPAIR_BELOW}%: "
        f"{_named(s['worn_homes'])}. {_LEVERS}"
    )


async def post_repair_job(ctx: RunContext[TurnRun], place: str, pay: int) -> str:
    """As island engineer: pin a paid public job on the Square board to repair a run-down
    building. The Treasury pays whoever repairs it (repair_place there).

    Args:
        place: The building or house to repair.
        pay: Euros from the Treasury, at most 25.
    """
    run = ctx.deps
    maps = get_map_manager()
    key = maps.resolve(place)
    found = maps.place(key) if key else None
    if found is None:
        raise Refused(f"There is no place called {place}.")
    condition = get_village_manager().condition(found.key)
    if condition >= REPAIR_BELOW:
        raise Refused(f"{found.name} is at {condition}%: a public repair job is for a building "
                      f"under {REPAIR_BELOW}%.")  # fmt: skip
    if not 1 <= pay <= MAX_PAY:
        raise Refused(f"Offer between €1 and €{MAX_PAY} for one repair.")
    mine = [j for j in public_jobs.board() if j["task"].startswith(public_jobs.ENGINEER_TASK)]
    if len(mine) >= MAX_OPEN:
        raise Refused(f"You already have {MAX_OPEN} repair jobs on the board. Wait for one to "
                      "be done or to come off.")  # fmt: skip
    if get_economy_manager().treasury() < pay:
        raise Refused("The Treasury cannot pay that.")
    task = f"{public_jobs.ENGINEER_TASK}: repair {found.name}"
    by = f"Engineer {agents.name_of(run.slug)}"
    return public_jobs.post(run, task, pay, by)


TOOLS = (
    ToolDef(survey_island, tier="situational", needs=_ENGINEER, minutes=5),
    ToolDef(post_repair_job, tier="situational", needs=_ENGINEER, minutes=5),
)
