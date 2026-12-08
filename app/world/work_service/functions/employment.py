"""Work in a closed economy (plan 15). A shift at your own place makes goods (producers) or
keeps your shop going; it pays nothing by itself. Working at someone else's place pays only
when they hired you: a daily wage, paid by the employer at 18:00 for the share of an 8-shift
day worked (the same rule as public salaries). Public servants are paid by the Treasury.
"""

from __future__ import annotations

import json

from pydantic_ai import RunContext

from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import events, world_state

__all__ = [
    "FARM_OUTPUT_PER_SHIFT",
    "PRODUCE",
    "TOOLS",
    "contract",
    "fire",
    "goods_for",
    "hire",
    "owner_of",
    "set_owners",
    "payday",
    "todo",
]

# place: the goods a shift there makes, in turn (the producer keeps them and sells them)
PRODUCE = {
    "farm": ("apple", "vegetables", "flour"),
    "port": ("fish",),
    "workshop": ("parts", "construction_material"),
    "graveyard": ("flowers",),
}
FARM_OUTPUT_PER_SHIFT = 4


def goods_for(place: str, shift_number: int) -> str | None:
    found = PRODUCE.get(place)
    return found[shift_number % len(found)] if found else None


def _load() -> list[dict]:
    return json.loads(world_state.get("contracts") or "[]")


def _save(found: list[dict]) -> None:
    world_state.set_value("contracts", json.dumps(found))


def contract(worker: str, place: str) -> dict | None:
    return next(
        (c for c in _load() if c["worker"] == worker and c["place"] == place and c["left"] > 0),
        None,
    )


def payday(round_no: int, pay, share_at) -> list[str]:
    """18:00: every employer pays the share of the day each hired worker worked (overtime
    outside 08:00 to 17:00 pays 25% more). ``pay`` moves money (employer, worker, amount);
    ``share_at`` gives a worker's share of a full day at a place since the last payday.
    Returns the names of workers left unpaid."""
    unpaid, kept = [], []
    for c in _load():
        amount = round(c["wage"] * share_at(c["worker"], round_no, c["place"]))
        if amount:
            try:
                pay(c["owner"], c["worker"], amount)
            except Refused:
                unpaid.append(agents.name_of(c["worker"]))
                events.append(
                    round_no,
                    "wage_unpaid",
                    actor=c["owner"],
                    target=c["worker"],
                    place=c["place"],
                    text=f"{agents.name_of(c['owner'])} could not "
                    f"pay {agents.name_of(c['worker'])}'s wage of £{amount}.",
                )
        c["left"] -= 1
        if c["left"] > 0:
            kept.append(c)
    _save(kept)
    return unpaid


_owners: dict[str, str] = {}  # place: the villager whose workplace it is (wired at start)


def set_owners(workplaces: dict[str, str]) -> None:
    _owners.clear()
    _owners.update({place: slug for slug, place in workplaces.items()})


def owner_of(place: str) -> str | None:
    return _owners.get(place)


async def hire(ctx: RunContext[TurnRun], villager: str, daily_wage: int, days: int) -> str:
    """Hire someone to work at your own workplace. At 18:00 each day you pay them the daily
    wage for the share of an 8-shift day they worked (4 shifts: half the wage).

    Args:
        villager: Who you hire.
        daily_wage: Pounds for a full 8-shift day.
        days: How many days (1 to 14).
    """
    run = ctx.deps
    slug = agents.slug_for(villager)
    if owner_of(run.place) != run.slug:
        raise Refused("You can only hire at your own workplace.")
    if slug is None or slug == run.slug or daily_wage < 1 or not 1 <= days <= 14:
        raise Refused("Name someone else, a daily wage of at least £1 and 1 to 14 days.")
    found = [c for c in _load() if not (c["worker"] == slug and c["place"] == run.place)]
    found.append(
        {
            "id": max([c["id"] for c in found] or [0]) + 1,
            "owner": run.slug,
            "worker": slug,
            "place": run.place,
            "wage": int(daily_wage),
            "left": int(days),
        }
    )
    _save(found)
    events.record(
        run,
        "hired",
        f"{agents.name_of(run.slug).split()[0]} hired "
        f"{agents.name_of(slug)} for {days} days at £{daily_wage} a day.",
        target=slug,
    )
    return f"{agents.name_of(slug)} is hired here for {days} days at £{daily_wage} a full day."


async def fire(ctx: RunContext[TurnRun], villager: str) -> str:
    """End someone's work at your workplace.

    Args:
        villager: Who.
    """
    slug = agents.slug_for(villager)
    _save([c for c in _load() if not (c["worker"] == slug and c["owner"] == ctx.deps.slug)])
    return f"{villager} no longer works for you."


def todo(slug: str) -> list[str]:
    return [
        f"You are hired at the {c['place'].replace('_', ' ')} by "
        f"{agents.name_of(c['owner'])}: {c['left']} shifts left at £{c['wage']}."
        for c in _load()
        if c["worker"] == slug
    ]


TOOLS = (
    ToolDef(hire, minutes=5),
    ToolDef(fire, minutes=2),
)
