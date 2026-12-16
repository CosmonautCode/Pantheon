"""Work in a closed economy (plan 15). A shift at your own place makes goods (producers) or
keeps your shop going; it pays nothing by itself. Working at someone else's place pays only
when they hired you: a daily wage, paid by the employer at 18:00 for the share of an 8-shift
day worked (the same rule as public salaries). Public servants are paid by the Treasury.
"""

from __future__ import annotations

import json

from pydantic_ai import RunContext

from app import defaults
from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import bodies, events, town, world_state
from app.world.economy_service import get_economy_manager

__all__ = [
    "FINISHED",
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
    "olive_grove": ("olives", "olives", "olive_oil"),
    "workshop": ("parts", "construction_material"),
    "graveyard": ("flowers",),
}
# Doc 35: every third Workshop shift makes a finished good for export, in turn.
FINISHED = ("chair", "lantern", "toolkit")


def goods_for(place: str, shift_number: int, day: int = 0) -> str | None:
    """What shift number ``shift_number`` of the day makes at ``place`` (``None``: nothing)."""
    if place == "workshop" and defaults.WORKSHOP_FINISHED and shift_number % 3 == 2:
        return FINISHED[(day + shift_number // 3) % len(FINISHED)]
    found = PRODUCE.get(place)
    return found[shift_number % len(found)] if found else None


def _load() -> list[dict]:
    return json.loads(world_state.get("contracts") or "[]")


def _save(found: list[dict]) -> None:
    world_state.set_value("contracts", json.dumps(found))


def contracts_of(worker: str) -> list[dict]:
    return [c for c in _load() if c["worker"] == worker and c["left"] > 0]


def seed_starting_contracts() -> None:
    """Once per world: the jobs that exist when it starts (Finch at the Kettle)."""
    if world_state.get("contracts_seeded"):
        return
    found = _load()
    for owner, worker, place, wage, days in defaults.STARTING_CONTRACTS:
        if not any(c["worker"] == worker and c["place"] == place for c in found):
            found.append(
                {
                    "id": max([c["id"] for c in found] or [0]) + 1,
                    "owner": owner,
                    "worker": worker,
                    "place": place,
                    "wage": wage,
                    "left": days,
                }
            )
    _save(found)
    world_state.set_value("contracts_seeded", "1")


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
                    f"pay {agents.name_of(c['worker'])}'s wage of €{amount}.",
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
        daily_wage: Euros for a full 8-shift day.
        days: How many days (1 to 14).
    """
    run = ctx.deps
    slug = agents.slug_for(villager)
    if owner_of(run.place) != run.slug:
        raise Refused("You can only hire at your own workplace.")
    if town.laws_of("state_jobs"):  # doc 34
        raise Refused("Private hiring is banned: every job is a state job.")
    if slug is None or slug == run.slug or daily_wage < 1 or not 1 <= days <= 14:
        raise Refused("Name someone else, a daily wage of at least €1 and 1 to 14 days.")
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
        f"{agents.name_of(slug)} for {days} days at €{daily_wage} a day.",
        target=slug,
    )
    return f"{agents.name_of(slug)} is hired here for {days} days at €{daily_wage} a full day."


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
        f"{agents.name_of(c['owner'])}: {c['left']} shifts left at €{c['wage']}."
        for c in _load()
        if c["worker"] == slug
    ]


async def give_golf_lesson(ctx: RunContext[TurnRun], villager: str) -> str:
    """Give someone here a golf lesson in the Park. They pay you the lesson fee.

    Args:
        villager: Your pupil.
    """
    run = ctx.deps
    slug = agents.slug_for(villager)
    pupil = bodies.get(slug) if slug else None
    if pupil is None or slug == run.slug or pupil.place != run.place:
        raise Refused(f"{villager} is not here.")
    get_economy_manager().sale(slug, run.slug, defaults.GOLF_LESSON_FEE, "A golf lesson")
    bodies.add_stats(slug, mood=3, social=3)
    bodies.add_stats(run.slug, mood=2, social=3, energy=-2)
    events.record(
        run,
        "golf_lesson",
        f"{agents.name_of(run.slug)} gave {pupil.first_name} a golf lesson in the Park.",
        target=slug,
    )
    return f"A lesson with {pupil.first_name}: you earn €{defaults.GOLF_LESSON_FEE}."


TOOLS = (
    ToolDef(
        give_golf_lesson,
        tier="place",
        places=frozenset({"park"}),
        needs=frozenset({"golfer"}),
        minutes=30,
    ),
    ToolDef(hire, minutes=5),
    ToolDef(fire, minutes=2),
)
