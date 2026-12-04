"""Work and care: paid shifts, study, treating others, teaching, helping."""

from __future__ import annotations

from pydantic_ai import RunContext

from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import REGULAR_ONLY, Refused, ToolDef, TurnRun
from app.foundation.database_service.models import Body
from app.foundation.database_service.repositories import bodies, events
from app.world.economy_service import get_economy_manager
from app.world.governance_service import get_governance_manager
from app.world.item_service import get_item_manager
from app.world.needs_service import get_needs_manager
from app.world.village_service import get_village_manager
from app.world.work_service.functions import skills

__all__ = [
    "TOOLS",
    "WAGE",
    "WORKPLACES",
    "help_with_work",
    "study_skill",
    "teach",
    "treat_agent",
    "work",
]

WAGE = 5  # the default; the live wage is in the economy rules (Economy tab)
WORKPLACES = {
    "mira": "clinic", "jonas": "farm", "odette": "library", "rex": "watch_house",
    "tilly": "cafe", "silas": "market", "ines": "workshop", "bram": "press", "pia": "park",
    "cyrus": "town_hall", "nell": "tavern", "hugo": "bank", "agnes": "graveyard",
    "vince": "black_market", "rosa": "port",
}  # fmt: skip
_JOBS = {  # place: (what the work is, goods made, the villager whose own place it is)
    "farm": ("work the fields", "apple", "jonas"),
    "workshop": ("work at the bench", "parts", "ines"),
    "cafe": ("help in the kitchen", "bread", "tilly"),
    "clinic": ("help the doctor", None, "mira"),
    "press": ("set type for the paper", None, "bram"),
    "watch_house": ("patrol the village", None, "rex"),
    "library": ("catalogue the archive", None, "odette"),
    "market": ("run a stall", None, "silas"),
    "park": ("busk and perform", None, "pia"),
    "town_hall": ("do clerk work", None, "cyrus"),
    "tavern": ("pull pints", None, "nell"),
    "bank": ("count the vault", None, "hugo"),
    "graveyard": ("dig and tend graves", "flowers", "agnes"),
    "black_market": ("run odd jobs", None, "vince"),
    "port": ("haul the nets", "fish", "rosa"),
}


def _me(slug: str) -> Body:
    body = bodies.get(slug)
    if body is None:
        raise Refused("You are not in the world.")
    return body


def _other(run: TurnRun, name: str) -> Body:
    slug = agents.slug_for(name)
    body = bodies.get(slug) if slug else None
    if body is None or slug == run.slug or body.place != run.place:
        raise Refused(f"{name} is not here.")
    return body


async def work(ctx: RunContext[TurnRun]) -> str:
    """Work a shift here for wages (double at your own workplace) and sometimes goods. Public
    servants (doctor, watchman, gravedigger, librarian) are paid a daily salary instead."""
    run, me = ctx.deps, _me(ctx.deps.slug)
    what, goods, owner = _JOBS[run.place]
    if run.place == "clinic" and me.skill("medicine") < 1:
        raise Refused("Only someone with Medicine skill can work at the Clinic.")
    if me.energy < 10:
        raise Refused("You are too tired to work. Rest or eat first.")
    unwell = run.slug in get_needs_manager().on_sick_leave(run.round)
    if unwell:
        bodies.add_stats(run.slug, mood=-5, health=-5)
    economy = get_economy_manager()
    rules = economy.rules()
    public = owner == run.slug and run.place in rules["public_jobs"]
    pay = 0 if public else get_village_manager().price("wage", int(rules["wage"]))
    pay *= 2 if owner == run.slug else 1
    if run.place == "park":
        pay += len([b for b in bodies.at_place("park") if b.slug != run.slug])  # tips
    tax = round(pay * get_governance_manager().tax_rate() / 100)
    if tax:
        economy.treasury_add(tax)
    pay -= tax
    to_bank = economy.garnish(run.slug, pay, run.round)
    pay -= to_bank
    total = economy.earn(run.slug, pay)
    bodies.add_stats(run.slug, energy=-6)
    note = ""
    if goods:
        try:
            get_item_manager().grant(run.slug, goods)
            note = f" and a {goods}"
        except Refused:
            note = ""
    events.record(run, "worked", f"{me.first_name} went to {what}.", data={"pay": pay})
    if unwell:
        note += ". You should be resting: it costs you mood and health"
    if public:
        return f"You {what}. Your salary is paid from the Treasury at 18:00{note}."
    bank_note = f" £{to_bank} went to the Bank for your overdue loan." if to_bank else ""
    return f"You {what}. You earn £{pay}{note}.{bank_note} You have £{total}."


async def study_skill(ctx: RunContext[TurnRun], skill: str) -> str:
    """Study a skill at the Library: medicine, farming, crafting, cooking, writing or trading.

    Args:
        skill: The skill to study.
    """
    run = ctx.deps
    level, raised = skills.practise(run.slug, skill, 1)
    bodies.add_stats(run.slug, energy=-4)
    me = _me(run.slug)
    events.record(run, "studied", f"{me.first_name} studied {skill} at the Library.")
    return f"Your {skill} is now level {level}." if raised else f"You learn a little {skill}."


async def treat_agent(ctx: RunContext[TurnRun], villager: str) -> str:
    """Treat a patient here at the Clinic (needs Medicine skill). Heals more with more skill.

    Args:
        villager: Your patient.
    """
    run, me = ctx.deps, _me(ctx.deps.slug)
    patient = _other(run, villager)
    heal = 10 + 5 * me.skill("medicine")
    after = bodies.add_stats(patient.slug, health=heal)
    bodies.update(patient.slug, sick=False)
    get_needs_manager().start_sick_leave(patient.slug, run.round)
    events.record(run, "treated", f"{me.first_name} treated {patient.first_name}.",
                  target=patient.slug, data={"deed": "treated", "heal": heal})  # fmt: skip
    return f"You treat {patient.first_name}. Their health is {after.health}."


async def teach(ctx: RunContext[TurnRun], villager: str, skill: str) -> str:
    """Spend time teaching a villager here a skill you know better than they do.

    Args:
        villager: Your student.
        skill: The skill to teach.
    """
    run, me = ctx.deps, _me(ctx.deps.slug)
    student = _other(run, villager)
    skill = skill.strip().lower()
    if me.skill(skill) <= student.skill(skill):
        raise Refused(f"You do not know {skill} better than {student.first_name}.")
    level, raised = skills.practise(student.slug, skill, 2)
    events.record(run, "taught", f"{me.first_name} taught {student.first_name} some {skill}.",
                  target=student.slug, data={"deed": "taught", "skill": skill})  # fmt: skip
    return f"{student.first_name} learns {skill}" + (f" (now level {level})." if raised else ".")


async def help_with_work(ctx: RunContext[TurnRun], villager: str) -> str:
    """Help a villager here with their work: you both earn £2 more this hour.

    Args:
        villager: Who you help.
    """
    run, me = ctx.deps, _me(ctx.deps.slug)
    other = _other(run, villager)
    economy = get_economy_manager()
    economy.earn(run.slug, 2)
    economy.earn(other.slug, 2)
    bodies.add_stats(run.slug, energy=-4, social=4)
    bodies.add_stats(other.slug, social=4)
    events.record(run, "helped", f"{me.first_name} helped {other.first_name} with the work.",
                  target=other.slug, data={"deed": "helped"})  # fmt: skip
    return f"You work alongside {other.first_name}. You both earn £2."


_WORKPLACES = frozenset(_JOBS)
TOOLS = (
    ToolDef(work, tier="place", places=_WORKPLACES, minutes=45, kinds=REGULAR_ONLY),
    ToolDef(study_skill, tier="place", places=frozenset({"library"}), minutes=45,
            kinds=REGULAR_ONLY),
    ToolDef(treat_agent, tier="place", places=frozenset({"clinic"}), minutes=20,
            needs=frozenset({"skill:medicine"})),
    ToolDef(teach, tier="situational", minutes=45, kinds=REGULAR_ONLY),
    ToolDef(help_with_work, tier="place", places=_WORKPLACES, minutes=45, kinds=REGULAR_ONLY),
)  # fmt: skip
