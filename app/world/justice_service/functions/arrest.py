"""Reporting and arresting (doc 35, the user's rule of 2026-12-16).

A witness or a victim reports a crime to an officer (the constable or the watchman) in person,
or at the Watch House. The report waits. An officer must find the suspect, be at the same place,
and arrest them: the suspect is taken to the Watch House and held, and the Warden rules on the
case within the hour. A crime nobody reports, or a suspect nobody catches, goes unpunished.
Stolen goods the suspect still carries go back to their owner at the arrest.
"""

from __future__ import annotations

from pydantic_ai import RunContext

from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import bodies, events, items, justice
from app.world.justice_service.functions import record, witness
from app.world.map_service import get_map_manager

__all__ = ["HOLD", "TOOLS", "arrest_suspect", "flags", "report_crime", "todo", "wanted"]

HOLD = 2  # hours held before the Warden's ruling sets the real detention


def _first(slug: str) -> str:
    return agents.name_of(slug).split()[0]


def wanted() -> list[dict]:
    """Reports waiting for an arrest."""
    return justice.complaints("reported", limit=200)


async def report_crime(ctx: RunContext[TurnRun], villager: str) -> str:
    """Report a crime you saw (or suffered) to the constable or the watchman: to one of them
    here, or at the Watch House. An officer must then find and arrest the suspect.

    Args:
        villager: Who did it.
    """
    run = ctx.deps
    slug = agents.slug_for(villager)
    if slug is None or slug == run.slug:
        raise Refused(f"You cannot report {villager}.")
    cops = witness.officers() - {run.slug}
    here = any(b.slug in cops for b in bodies.at_place(run.place))
    if run.place != get_map_manager().or_fallback("watch_house") and not here:
        raise Refused("Report it to the constable or the watchman in person, or at the Watch "
                      "House.")  # fmt: skip
    seen = witness.crimes_seen_by(run.slug, slug)
    if not seen:
        raise Refused(f"You did not see {agents.name_of(slug)} commit a crime that is not "
                      "already reported.")  # fmt: skip
    entry = seen[-1]
    cid = witness.report(entry, run.slug, run.round)
    witness.mark_reported(entry, cid)
    return f"Report #{cid} is taken. An officer must now find and arrest {_first(slug)}."


def _give_back(run: TurnRun, slug: str, cases: list[dict]) -> list[str]:
    """Return each stolen item the suspect still carries to its owner. Returns what went back."""
    carried = {item["id"]: item for item in items.held(slug)}
    back, seen = [], set()
    for crime in (c for case in cases for c in record.evidence(case)):
        victim, kind = record.victim_of(crime), crime["data"].get("item")
        if crime["kind"] != "stole" or not kind or crime["id"] in seen:
            continue
        if victim not in agents.slugs():
            continue
        seen.add(crime["id"])
        exact = crime["data"].get("item_id")
        item_id = exact if exact in carried else None
        if exact is None:  # an older save names only the kind
            item_id = next((i for i, item in carried.items() if item["kind"] == kind), None)
        if item_id is None:
            continue
        carried.pop(item_id)
        items.move(item_id, victim, "hand")
        back.append(f"a {kind} to {_first(victim)}")
        events.record(run, "returned", f"{_first(run.slug)} took a stolen {kind} from "
                      f"{_first(slug)} and gave it back to {_first(victim)}.", target=victim,
                      data={"reach": "village", "public_record": True})  # fmt: skip
    return back


async def arrest_suspect(ctx: RunContext[TurnRun], villager: str) -> str:
    """As constable or watchman: arrest a reported suspect who is here with you. They are taken
    to the Watch House, and the Warden rules on the case.

    Args:
        villager: The suspect.
    """
    run = ctx.deps
    slug = agents.slug_for(villager)
    body = bodies.get(slug) if slug else None
    if body is None or body.is_dead or body.place != run.place:
        raise Refused(f"{villager} is not here. Find them first.")
    cases = [c for c in wanted() if c["accused"] == slug]
    if not cases:
        raise Refused(f"Nobody has reported {body.first_name} for a crime. You need a report "
                      "(or to see it yourself) before an arrest.")  # fmt: skip
    back = _give_back(run, slug, cases)
    for case in cases:
        justice.set_status(case["id"], "open")  # the Warden rules within the hour
    cell = get_map_manager().or_fallback("watch_house")
    bodies.update(slug, status="detained", status_until=run.round + HOLD, place=cell)
    numbers = ", ".join(f"#{c['id']}" for c in cases)
    events.record(run, "arrested", f"{_first(run.slug)} arrested {body.first_name} "
                  f"(report {numbers}) and took them to the Watch House.", target=slug,
                  data={"reach": "village", "public_record": True})  # fmt: skip
    given = f" You return the stolen goods: {', '.join(back)}." if back else ""
    return f"You arrest {body.first_name} and take them to the Watch House for the Warden.{given}"


def flags(run: TurnRun) -> set[str]:
    cops = witness.officers()
    found = {"officer"} if run.slug in cops else set()
    if any(b.slug in cops and b.slug != run.slug for b in bodies.at_place(run.place)):
        found.add("officer_here")
    if witness.crimes_seen_by(run.slug):
        found.add("saw_crime")
    return found


def todo(slug: str) -> list[str]:
    """An officer's list of suspects to find, with where each was last seen."""
    if slug not in witness.officers():
        return []
    maps, lines = get_map_manager(), []
    for case in wanted()[:4]:
        suspect = bodies.get(case["accused"])
        if suspect is None or suspect.is_dead:
            continue
        where = maps.place(suspect.place)
        lines.append(f"Wanted: {suspect.name} (report #{case['id']}: {case['what']}). Last seen "
                     f"at {where.name if where else suspect.place}. Go there and arrest them "
                     "(arrest_suspect).")  # fmt: skip
    return lines


TOOLS = (
    ToolDef(report_crime, tier="situational", needs=frozenset({"saw_crime"}), minutes=10),
    ToolDef(arrest_suspect, tier="situational", needs=frozenset({"officer"}), minutes=15),
)
