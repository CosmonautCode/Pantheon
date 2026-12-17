"""A villager's usual day, as a to-do line: work at their own place in working hours.
The doctor's line sends her home at night unless a patient lies at the Clinic."""

from __future__ import annotations

from app import defaults
from app.foundation.common_service import village_time
from app.foundation.database_service.repositories import bodies
from app.world.map_service import get_map_manager
from app.world.needs_service import get_needs_manager
from app.world.village_service import get_village_manager
from app.world.work_service.functions import employment
from app.world.work_service.functions.tools import WORKPLACES

__all__ = ["routine", "workplace"]


def workplace(slug: str) -> str | None:
    """Their own place, their public role's, or where they are hired."""
    contract = next((c for c in employment.contracts_of(slug)), None)
    role = defaults.PUBLIC_ROLES.get(slug)
    return WORKPLACES.get(slug) or (role or {}).get("place") or (contract or {}).get("place")


def routine(slug: str, round_no: int) -> list[str]:
    role = defaults.PUBLIC_ROLES.get(slug)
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
    if place == "farm" and get_map_manager().place("olive_grove"):
        line += (" You also own the Olive Grove and Press: work there for olives and olive oil, "
                 "which the boat buys.")  # fmt: skip
    if role:
        line += f" You are the island's {role['title']}, paid a salary by the Treasury."
        line += _role_line(slug)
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


def _role_line(slug: str) -> str:
    """What a public role is for, so the villager does it."""
    if slug == "kodi":
        village, maps = get_village_manager(), get_map_manager()
        worn = [p.name for p in maps.places() if village.condition(p.key) < 60][:4]
        where = ", ".join(worn) if worn else "nothing needs it now"
        return (
            " Repair buildings and houses with construction material (repair_place); "
            f"run down now: {where}."
        )
    if slug == "waffles":
        return " Keep the accounts, read the Treasury notice and advise the governor and council."
    if slug == "moba":
        return " Keep the Park tidy, and give golf lessons there (give_golf_lesson) for a fee."
    return ""
