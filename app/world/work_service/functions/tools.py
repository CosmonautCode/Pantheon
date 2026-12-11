"""Work and care: paid shifts, study, treating others, teaching, helping."""

from __future__ import annotations

from pydantic_ai import RunContext

from app import defaults
from app.foundation.common_service import agents, village_time
from app.foundation.common_service.models.tools import REGULAR_ONLY, Refused, ToolDef, TurnRun
from app.foundation.database_service.models import Body
from app.foundation.database_service.repositories import bodies, events, metric_flows
from app.world.economy_service import get_economy_manager
from app.world.item_service import get_item_manager
from app.world.needs_service import get_needs_manager
from app.world.work_service.functions import employment, skills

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
_JOBS = {  # place: (what the work is, goods made, the villager whose own place it is)
    "farm": ("work the fields", "apple", "jonas"),
    "workshop": ("work at the bench", "parts", "kodi"),
    "cafe": ("help in the kitchen", "bread", "tilly"),
    "clinic": ("help the doctor", None, "mira"),
    "press": ("set type for the paper", None, "bram"),
    "watch_house": ("patrol the village", None, "rex"),
    "library": ("catalogue the archive", None, "odette"),
    "market": ("run a stall", None, "silas"),
    "park": ("busk and perform", None, None),  # nobody's own: Moba keeps it as a public role
    "town_hall": ("do clerk work", None, "cyrus"),
    "tavern": ("pull pints", None, "nell"),
    "bank": ("count the vault", None, "hugo"),
    "graveyard": ("dig and tend graves", "flowers", "agnes"),
    "black_market": ("run odd jobs", None, "vince"),
    "port": ("haul the nets", "fish", "rosa"),
    "olive_grove": ("tend the olives and work the press", "olive_oil", "jonas"),
}


def _shifts_today(slug: str, round_no: int) -> int:
    day = village_time.day_of(round_no)
    return sum(1 for e in events.latest(800, kind="worked")
               if e["actor"] == slug and village_time.day_of(e["round"]) == day)  # fmt: skip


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
    someone else's place you work only when they hired you, and they pay your wage."""
    run, me = ctx.deps, _me(ctx.deps.slug)
    what, goods, owner = _JOBS[run.place]
    if run.place == "clinic" and me.skill("medicine") < 1:
        raise Refused("Only someone with Medicine skill can work at the Clinic.")
    if me.energy < defaults.TIRED_ENERGY:
        raise Refused("You are too tired to work. Eat, rest or go home and sleep.")
    if village_time.hour_of(run.round) == defaults.LUNCH_HOUR:
        raise Refused(
            "It is the lunch break (12:00 to 13:00). Eat and rest; work resumes at 13:00."
        )
    if _shifts_today(run.slug, run.round) >= defaults.MAX_SHIFTS:
        raise Refused(f"You have worked {defaults.MAX_SHIFTS} shifts today. Rest, eat, see people.")
    unwell = run.slug in get_needs_manager().on_sick_leave(run.round)
    if unwell:
        bodies.add_stats(run.slug, mood=-5, health=-5)
    economy = get_economy_manager()
    own = owner == run.slug
    role = defaults.PUBLIC_ROLES.get(run.slug, {}).get("place") == run.place  # a public role
    public = (own and run.place in economy.rules()["public_jobs"]) or role
    hired = None if own or role else employment.contract(run.slug, run.place)
    if not own and not role and hired is None:
        raise Refused("Nobody has hired you here. Ask the owner to hire you, or work at your own "
                      "place.")  # fmt: skip
    pay, to_bank, note = 0, 0, ""
    # A hired worker is paid by the employer at 18:00 for the share of the day worked.
    if run.place == "park" and own:  # busking: those listening tip a euro if they can
        for body in bodies.at_place("park"):
            if body.slug != run.slug and body.credits > 0:
                pay += economy.sale(body.slug, run.slug, 1, "A tip")
    goods = employment.goods_for(run.place, _shifts_today(run.slug, run.round)) if own else None
    bodies.add_stats(run.slug, energy=-defaults.SHIFT_ENERGY)
    made = 0
    if goods:
        try:
            quantity = defaults.FARM_OUTPUT_PER_SHIFT if run.place == "farm" else 1
            produced = get_item_manager().grant(run.slug, goods, quantity)
            if run.place == "farm":
                item_name = {
                    "apple": "apple" if produced == 1 else "apples",
                    "vegetables": "vegetable" if produced == 1 else "vegetables",
                    "flour": "bag of flour" if produced == 1 else "bags of flour",
                }[goods]
                made = f"{produced} {item_name}"
            else:
                made = goods.replace("_", " ")
            note = f" You made {made}: sell it at the Market, to a shop or to the boat."
        except Refused:
            produced = 0
            note = " Your hands are full, so nothing more could be made."
    if goods and get_item_manager().is_food(goods):
        metric_flows.add(run.round, food_produced=produced)
    events.record(
        run,
        "worked",
        f"{me.first_name} went to {what}.",
        data={"pay": pay, "employer": hired["owner"] if hired else None},
    )
    if unwell:
        note += " You should be resting: it costs you mood and health."
    if public:
        return f"You {what}. Your salary is paid from the Treasury at 18:00.{note}"
    bank_note = f" €{to_bank} went to the Bank for your overdue loan." if to_bank else ""
    total = bodies.get(run.slug).credits
    if hired:
        earned = f" {agents.name_of(hired['owner']).split()[0]} pays your day's wage at 18:00."
    else:
        earned = (
            f" You earn €{pay}." if pay else " A shift pays nothing itself: you earn by selling."
        )
    return f"You {what}.{earned}{note}{bank_note} You have €{total}."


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
