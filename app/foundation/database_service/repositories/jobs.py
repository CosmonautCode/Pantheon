"""The job register (plan 37): who works where, per world. Stored as JSON in ``world_state``.

One record per villager with a job: ``{"place", "post", "title", "salary", "wage", "since"}``.

- ``post`` is ``keeper`` (runs the place: owns the shop, takes the sales, can hire) or ``staff``
  (works there for the keeper, or for the Treasury at a public place). A place has one keeper.
- ``salary`` is a public role's full-day Treasury salary (0 for none). ``title`` names the role.
- ``wage`` is a staff member's full-day wage, paid by the keeper (0 for none).

A dead, removed or departed villager holds no job: ``keeper_of`` and ``holders`` skip them at
once, and ``work_service`` clears their record each hour and tells the village.
"""

from __future__ import annotations

import json

from app.foundation.database_service.errors import DatabaseNotConfigured
from app.foundation.database_service.models import AWAY, REMOVED
from app.foundation.database_service.repositories import bodies, world_state

__all__ = [
    "KEEPER", "STAFF", "active", "all_jobs", "clear", "holders", "is_seeded", "job_of",
    "keeper_of", "left_jobs", "mark_seeded", "mark_seen", "remember_left", "roles", "seen",
    "set_job", "set_vacancy", "staff_of", "vacancy_records",
]  # fmt: skip

KEEPER, STAFF = "keeper", "staff"
_KEY, _LEFT, _VACANT = "jobs", "jobs_left", "jobs_vacant"
_SEEDED, _SEEN = "jobs_seeded", "jobs_seen"


def _load(key: str) -> dict:
    try:
        return json.loads(world_state.get(key) or "{}")
    except DatabaseNotConfigured:
        return {}


def _save(key: str, value: dict) -> None:
    world_state.set_value(key, json.dumps(value))


def active(slug: str) -> bool:
    """Alive, on the island and in the simulation."""
    body = bodies.get(slug)
    return body is not None and not body.is_dead and body.status != AWAY and body.place != REMOVED


def all_jobs() -> dict[str, dict]:
    """Every record, also of villagers no longer able to work (the hourly sweep clears them)."""
    return _load(_KEY)


def holders() -> dict[str, dict]:
    """The records of villagers who can work now."""
    return {slug: job for slug, job in _load(_KEY).items() if active(slug)}


def job_of(slug: str) -> dict | None:
    return holders().get(slug)


def keeper_of(place: str) -> str | None:
    return next((s for s, j in holders().items() if j["place"] == place and j["post"] == KEEPER),
                None)  # fmt: skip


def staff_of(place: str) -> list[str]:
    return [s for s, j in holders().items() if j["place"] == place and j["post"] == STAFF]


def roles() -> dict[str, dict]:
    """Public roles: ``{slug: {"place", "salary", "title"}}`` for every holder with a salary."""
    return {s: {"place": j["place"], "salary": int(j["salary"]), "title": j.get("title", "")}
            for s, j in holders().items() if int(j.get("salary") or 0) > 0}  # fmt: skip


def set_job(slug: str, place: str, post: str, round_no: int, *, title: str = "",
            salary: int = 0, wage: int = 0) -> dict:  # fmt: skip
    found = _load(_KEY)
    found[slug] = {"place": place, "post": post, "title": title, "salary": int(salary),
                   "wage": int(wage), "since": round_no}  # fmt: skip
    _save(_KEY, found)
    return found[slug]


def clear(slug: str) -> dict | None:
    """Remove a villager's job. Returns the record it had."""
    found = _load(_KEY)
    old = found.pop(slug, None)
    if old is not None:
        _save(_KEY, found)
    return old


def remember_left(slug: str, job: dict) -> None:
    """Keep the job someone lost, so a revived villager can have it back while it is vacant."""
    found = _load(_LEFT)
    found[slug] = job
    _save(_LEFT, found)


def left_jobs() -> dict[str, dict]:
    return _load(_LEFT)


def vacancy_records() -> dict[str, dict]:
    """Places whose keeper left: ``{place: {"since", "salary", "title", "prev"}}``. A place that
    never had a keeper has no record, but is vacant all the same."""
    return _load(_VACANT)


def set_vacancy(place: str, record: dict | None) -> None:
    found = _load(_VACANT)
    if record is None:
        found.pop(place, None)
    else:
        found[place] = record
    _save(_VACANT, found)


def seen() -> set[str]:
    """Villagers already given their starting job (or found to have none)."""
    return set(_load(_SEEN).get("slugs", []))


def mark_seen(slugs: set[str]) -> None:
    _save(_SEEN, {"slugs": sorted(seen() | set(slugs))})


def is_seeded() -> bool:
    try:
        return world_state.get(_SEEDED) == "1"
    except DatabaseNotConfigured:
        return False


def mark_seeded() -> None:
    world_state.set_value(_SEEDED, "1")
