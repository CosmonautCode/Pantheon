"""Work and care: paid shifts, study, treating others, teaching, helping."""

from __future__ import annotations

from pydantic_ai import RunContext

from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import REGULAR_ONLY, Refused, ToolDef, TurnRun
from app.foundation.database_service.models import Body
from app.foundation.database_service.repositories import bodies, events
from app.world.needs_service import get_needs_manager
from app.world.work_service.functions import shift, skills

__all__ = [
    "TOOLS",
    "WORKPLACES",
    "help_with_work",
    "study_skill",
    "teach",
    "treat_agent",
    "work",
]

# A full day of 8 shifts (2 energy each) plus 16 waking hours (3 an hour) costs 64 of 80.
WORKPLACES = {
    "mira": "clinic", "jonas": "farm", "odette": "library", "rex": "watch_house",
    "tilly": "cafe", "silas": "market", "kodi": "workshop", "bram": "press",
    "cyrus": "town_hall", "nell": "tavern", "hugo": "bank", "agnes": "graveyard",
    "vince": "black_market", "rosa": "port",
}  # fmt: skip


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
    if body.is_dead:
        raise Refused(f"{body.first_name} is dead. Nothing can be done for them now.")
    return body


async def work(ctx: RunContext[TurnRun]) -> str:
    """Work a shift. At your own place you make goods to sell (Farm, Olive Grove, Harbour,
    Workshop, Graveyard) or keep your shop going; public servants are paid a daily salary. At
    someone else's place you work only when they hired you, and they pay your wage. For
    several hours in a row, use start_shift."""
    run = ctx.deps
    event_id, found = shift.play(run.slug, run.place, run.round)
    run.events.append(event_id)
    what, note = shift.JOBS[run.place][0], found["note"]
    if found["public"]:
        return f"You {what}. Your salary is paid from the Treasury at 18:00.{note}"
    total = bodies.get(run.slug).credits
    if found["hired"]:
        boss = agents.name_of(found["hired"]["owner"]).split()[0]
        earned = f" {boss} pays your day's wage at 18:00."
    else:
        pay = found["pay"]
        earned = f" You earn €{pay}." if pay else " A shift pays nothing: you earn by selling."
    return f"You {what}.{earned}{note} You have €{total}."


async def study_skill(ctx: RunContext[TurnRun], skill: str) -> str:
    """Study a skill at the Library, an hour at a time. Two hours bring a new skill to level 1;
    levels 2 and 3 take longer. Medicine: treat and revive people, work at the Clinic. Farming,
    crafting: make more goods, repair better. Cooking: more portions. Writing: readers pay you
    more. Trading: no stall fee, better prices. Working at a skill teaches it too, but slowly.

    Args:
        skill: medicine, farming, crafting, cooking, writing or trading.
    """
    run = ctx.deps
    skill = skill.strip().lower()
    level, raised = skills.practise(run.slug, skill, skills.STUDY)
    bodies.add_stats(run.slug, energy=-4)
    me = _me(run.slug)
    events.record(run, "studied", f"{me.first_name} studied {skill} at the Library.")
    if raised:
        return f"Your {skill} is now level {level}: {skills.benefit(skill, level)}."
    return (f"You learn some {skill}. Hours of study left to level {level + 1}: "
            f"{skills.study_hours(run.slug, skill)}.")  # fmt: skip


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
    level, raised = skills.practise(student.slug, skill, skills.LESSON)
    events.record(run, "taught", f"{me.first_name} taught {student.first_name} some {skill}.",
                  target=student.slug, data={"deed": "taught", "skill": skill})  # fmt: skip
    return f"{student.first_name} learns {skill}" + (f" (now level {level})." if raised else ".")


async def help_with_work(ctx: RunContext[TurnRun], villager: str) -> str:
    """Help a villager here with their work: company and goodwill (no pay).

    Args:
        villager: Who you help.
    """
    run, me = ctx.deps, _me(ctx.deps.slug)
    other = _other(run, villager)
    bodies.add_stats(run.slug, energy=-2, social=4)
    bodies.add_stats(other.slug, social=4)
    events.record(run, "helped", f"{me.first_name} helped {other.first_name} with the work.",
                  target=other.slug, data={"deed": "helped"})  # fmt: skip
    return f"You work alongside {other.first_name}. They will remember it."


_WORKPLACES = frozenset(shift.JOBS)
TOOLS = (
    ToolDef(work, tier="place", places=_WORKPLACES, minutes=45, kinds=REGULAR_ONLY),
    ToolDef(study_skill, tier="place", places=frozenset({"library"}), minutes=45,
            kinds=REGULAR_ONLY),
    ToolDef(treat_agent, tier="place", places=frozenset({"clinic"}), minutes=20,
            needs=frozenset({"skill:medicine"})),
    ToolDef(teach, tier="situational", minutes=45, kinds=REGULAR_ONLY),
    ToolDef(help_with_work, tier="place", places=_WORKPLACES, minutes=45, kinds=REGULAR_ONLY),
)  # fmt: skip
