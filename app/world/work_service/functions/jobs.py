"""Who works where (plan 37): the starting jobs, vacancies, and filling them.

Every workplace has at most one keeper (who runs it and takes its sales) and any number of staff.
Jobs start from each agent's ``workplace`` (set in the agent editor). When a keeper dies, is
taken away or leaves, the hourly ``sweep`` clears the job and tells the village; the place's
shelf stays with it and passes to the next keeper. A revived villager gets their old job back
if it is still vacant, and a newcomer takes the workplace in its profile if it is vacant.

The register itself is ``repositories.jobs``; this module holds the rules.
"""

from __future__ import annotations

from app import defaults
from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import Refused
from app.foundation.database_service.repositories import bodies, events, items
from app.foundation.database_service.repositories import jobs as register
from app.world.economy_service import get_economy_manager
from app.world.map_service import get_map_manager
from app.world.work_service.functions import shift

__all__ = [
    "SECRET", "assign", "is_public", "place_name", "quit", "seed", "sweep", "vacancies",
]  # fmt: skip

SECRET = frozenset({"black_market"})  # never named in public lists of vacancies


def place_name(place: str) -> str:
    found = get_map_manager().place(place)
    return found.name if found else place.replace("_", " ")


def is_public(place: str) -> bool:
    """A public post: paid by the Treasury, filled by the governor."""
    record = register.vacancy_records().get(place, {})
    return (
        place in get_economy_manager().rules()["public_jobs"] or int(record.get("salary") or 0) > 0
    )


def _workable(place: str) -> bool:
    return place in shift.JOBS and get_map_manager().place(place) is not None


def _staff_wage(place: str) -> int:
    """A shop's or a producer's staff are paid the wage guide by the keeper."""
    return 0 if is_public(place) else int(get_economy_manager().rules()["wage"])


def _role(slug: str, place: str) -> dict:
    role = defaults.PUBLIC_ROLES.get(slug) or {}
    return role if role.get("place") == place else {}


def _start(slug: str, place: str, round_no: int) -> None:
    """Give ``slug`` their profile's workplace: keeper when free, else staff."""
    role = _role(slug, place)
    if register.keeper_of(place) is None:
        register.set_job(slug, place, register.KEEPER, round_no, title=role.get("title", ""),
                         salary=int(role.get("salary") or 0))  # fmt: skip
    else:  # a role the Treasury pays is not paid a wage by the keeper as well
        salary = int(role.get("salary") or 0)
        register.set_job(slug, place, register.STAFF, round_no, title=role.get("title", ""),
                         salary=salary, wage=0 if salary else _staff_wage(place))  # fmt: skip


def seed(round_no: int) -> None:
    """Once per world: every agent starts at the workplace in their profile."""
    if register.is_seeded():
        return
    found = set()
    keepers = set(defaults.STARTING_KEEPERS.values())  # a named keeper is seated first
    for profile in sorted(agents.profiles(), key=lambda p: p.slug not in keepers):
        found.add(profile.slug)
        if profile.workplace and _workable(profile.workplace) and register.active(profile.slug):
            _start(profile.slug, profile.workplace, round_no)
    register.mark_seen(found)
    register.mark_seeded()


def _hand_over(place: str, keeper: str) -> None:
    """The shelf stays with the place: the last keeper's stock passes to the new one."""
    prev = register.vacancy_records().get(place, {}).get("prev")
    if prev and prev != keeper:
        for item in items.held(prev, "shop"):
            items.move(item["id"], keeper, "shop")


def _vacate(slug: str, job: dict, round_no: int, why: str) -> None:
    if job["post"] != register.KEEPER:
        return
    register.set_vacancy(job["place"], {"since": round_no, "salary": int(job.get("salary") or 0),
                                        "title": job.get("title", ""), "prev": slug})  # fmt: skip
    events.append(round_no, "job_vacant", actor=slug, place=job["place"],
                  text=f"{place_name(job['place'])} has no keeper now: {why}",
                  data={"reach": "village"})  # fmt: skip


def assign(slug: str, place: str, round_no: int, how: str) -> str:
    """Give ``slug`` the job at ``place`` (keeper if vacant, else staff). Leaves any old job.
    ``how`` ends the village's notice, e.g. "took it over". Raises ``Refused``."""
    if not _workable(place):
        raise Refused(f"There is no work at {place_name(place)} on this island.")
    if not register.active(slug) or agents.is_player(slug):
        raise Refused(f"{agents.name_of(slug)} cannot take a job now.")
    old = register.job_of(slug)
    promoted = old and old["post"] == register.STAFF and register.keeper_of(place) is None
    if old and old["place"] == place and not promoted:  # staff may step up to keeper
        raise Refused(f"{agents.name_of(slug)} already works at {place_name(place)}.")
    if old:
        quit(slug, round_no, notice=False)
    record = register.vacancy_records().get(place, {})
    if register.keeper_of(place) is None:
        _hand_over(place, slug)
        register.set_job(slug, place, register.KEEPER, round_no, title=record.get("title", ""),
                         salary=int(record.get("salary") or 0))  # fmt: skip
        register.set_vacancy(place, None)
        post = "keeps"
    else:
        register.set_job(slug, place, register.STAFF, round_no, wage=_staff_wage(place))
        post = "works at"
    text = f"{agents.name_of(slug)} now {post} {place_name(place)}: {how}."
    events.append(round_no, "job_taken", actor=slug, place=place, text=text,
                  data={"reach": "village", "public_record": True})  # fmt: skip
    return text


def quit(slug: str, round_no: int, notice: bool = True) -> dict:
    """Leave one's job. Raises ``Refused`` for someone with none."""
    job = register.clear(slug)
    if job is None:
        raise Refused("You have no job to leave.")
    name = agents.name_of(slug)
    _vacate(slug, job, round_no, f"{name} left the job.")
    if notice and job["post"] != register.KEEPER:
        events.append(round_no, "job_left", actor=slug, place=job["place"],
                      text=f"{name} left the job at {place_name(job['place'])}.")  # fmt: skip
    return job


def _gone_why(slug: str) -> str:
    body = bodies.get(slug)
    dead = body is not None and body.is_dead
    return f"{agents.name_of(slug)} {'is dead' if dead else 'is gone'}."


def sweep(round_no: int) -> None:
    """Each hour: clear the jobs of those who can no longer work, give a revived villager their
    old job back while it is vacant, and give a newcomer the workplace in their profile."""
    for slug, job in register.all_jobs().items():
        if not register.active(slug):
            register.clear(slug)
            register.remember_left(slug, job)
            _vacate(slug, job, round_no, _gone_why(slug))
    for slug, job in register.left_jobs().items():
        if register.active(slug) and not register.job_of(slug):
            if register.keeper_of(job["place"]) is None and _workable(job["place"]):
                assign(slug, job["place"], round_no, "back at the old job")
    new = [p for p in agents.profiles() if p.slug not in register.seen()]
    for profile in new:
        place = profile.workplace
        if place and _workable(place) and register.keeper_of(place) is None:
            if register.active(profile.slug):
                assign(profile.slug, place, round_no, "a newcomer to the trade")
    register.mark_seen({p.slug for p in new if register.active(p.slug)})


def vacancies(public_only: bool = False) -> list[str]:
    """Workplaces on this island with no keeper, as place keys."""
    found = [p for p in shift.JOBS if _workable(p) and register.keeper_of(p) is None]
    return [p for p in found if not public_only or p not in SECRET]
