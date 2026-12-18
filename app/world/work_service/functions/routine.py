"""A villager's usual day, as a to-do line: work at their own place in working hours.
The doctor's line sends her home at night unless a patient lies at the Clinic."""

from __future__ import annotations

from app.foundation.common_service import agents, village_time
from app.foundation.database_service.repositories import bodies
from app.foundation.database_service.repositories import jobs as register
from app.world.map_service import get_map_manager
from app.world.needs_service import get_needs_manager
from app.world.village_service import get_village_manager
from app.world.work_service.functions import employment

__all__ = ["routine", "workplace"]


def workplace(slug: str) -> str | None:
    """Their job's place (plan 37: the job register), or where they are hired."""
    job = register.job_of(slug)
    contract = next((c for c in employment.contracts_of(slug)), None)
    return (job or {}).get("place") or (contract or {}).get("place")


def routine(slug: str, round_no: int) -> list[str]:
    job = register.job_of(slug) or {}
    role = job if int(job.get("salary") or 0) > 0 else None
    place = workplace(slug)
    body = bodies.get(slug)
    if place is None or body is None:
        return []
    found = get_map_manager().place(place)
    if found is None:  # doc 35: the island has no such place (yet): it could be built
        missing = place.replace("_", " ")
        return [f"Your trade has no workplace on this island: there is no {missing}. Find other "
                "work, or ask the Government Hall to build one."]  # fmt: skip
    name = found.name
    hour = village_time.hour_of(round_no)
    line = f"Your usual day: your work is at {name} from 08:00 to 17:00, with a lunch break "
    line += "from 12:00 to 13:00 (work outside those hours is paid 25% more as overtime). "
    line += "Eat breakfast early, then go to work; sleep at home by midnight."
    if hour == 12:
        line += " It is the lunch break now: eat and rest, nobody works."
    elif 8 <= hour < 17 and body.place != place:
        line += f" It is working hours now and you are not at {name}."
    line += _post_line(job, name)
    if role:
        title = role.get("title") or "public servant"
        line += f" You are the island's {title}, paid a salary by the Treasury."
        line += _role_line(slug, place)
    if place == "clinic" and get_needs_manager().is_bedtime(round_no):
        line += _night_at_clinic()
    return [line]


def _night_at_clinic() -> str:
    """The doctor sleeps at night: no night shift unless a patient lies at the Clinic."""
    patients = [b for b in bodies.at_place("clinic") if b.status == "unconscious"]
    if patients:
        names = ", ".join(b.first_name for b in patients)
        return f" It is night, but {names} lies unconscious at the Clinic: see to them first."
    return " It is night and nobody needs the Clinic: go home and sleep."


def _post_line(job: dict, name: str) -> str:
    """Keeper or staff (plan 37): who runs the place, and who pays."""
    if job.get("post") == register.KEEPER:
        return f" You keep {name}: you run it, take its sales and can hire (hire)."
    if job.get("post") != register.STAFF:
        return ""
    keeper = register.keeper_of(job["place"])
    if keeper is None:
        return (f" Nobody keeps {name} now, so nobody pays for work there: take it over "
                "(take_over) or find other work.")  # fmt: skip
    wage = int(job.get("wage") or 0)
    pay = f", who pays you €{wage} a full day" if wage else ""
    return f" You work there for {agents.name_of(keeper)}{pay}."


def _role_line(slug: str, place: str) -> str:
    """What a public role is for, so the villager does it."""
    if place == "workshop":
        village, maps = get_village_manager(), get_map_manager()
        worn = [p.name for p in maps.places() if village.condition(p.key) < 60][:4]
        where = ", ".join(worn) if worn else "nothing needs it now"
        return (
            " Repair buildings and houses with construction material (repair_place); "
            f"run down now: {where}."
        )
    if place == "town_hall":
        return " Keep the accounts, read the Treasury notice and advise the governor and council."
    if place == "park":
        golf = " and give golf lessons there (give_golf_lesson) for a fee" if slug == "moba" else ""
        return f" Keep the Park tidy{golf}."
    return ""
