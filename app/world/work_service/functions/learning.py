"""Learning by doing, and what a villager is told about skills (doc 36).

Once an hour the new events are read: a shift, a cooked dish, a harvest, a repair, a treatment, a
sale or an article is a deed of the skill it uses. A villager gets one deed a skill an hour at
most, and ``DEEDS`` of them make one point of practice. Study at the Library is much faster.

State: ``world_state["skills_seen"]`` (the last event read); ``<skill>_done`` in the skills map.
"""

from __future__ import annotations

from app import defaults
from app.foundation.common_service import village_time
from app.foundation.database_service.models import Body
from app.foundation.database_service.repositories import bodies, events, world_state
from app.world.map_service import get_map_manager
from app.world.work_service.functions import skills

__all__ = ["DEEDS", "TRADE_OF", "describe", "on_round", "todo"]

DEEDS = 4
TRADE_OF = {  # workplace: the skill its work uses
    "farm": "farming", "olive_grove": "farming", "workshop": "crafting", "cafe": "cooking",
    "tavern": "cooking", "clinic": "medicine", "press": "writing", "library": "writing",
    "market": "trading", "black_market": "trading", "bank": "trading",
}  # fmt: skip
_DEED_OF = {  # event kind: the skill its actor used
    "cooked": "cooking", "harvested": "farming", "crafted": "crafting", "repaired": "crafting",
    "treated": "medicine", "article_written": "writing", "sold": "trading",
    "listed": "trading", "exported": "trading",
}  # fmt: skip
_GONE = ("dead", "zombie", "away")


def _deed(event: dict) -> str | None:
    if event["kind"] == "worked":
        return TRADE_OF.get(event["place"])
    return _DEED_OF.get(event["kind"])


def _count(slug: str, skill: str, round_no: int) -> None:
    body = bodies.get(slug)
    if body is None or body.is_dead or body.skill(skill) >= defaults.SKILL_MAX_LEVEL:
        return
    done = body.skill(f"{skill}_done") + 1
    bodies.update(slug, skills={**body.skills, f"{skill}_done": done % DEEDS})
    if done < DEEDS:
        return
    level, raised = skills.practise(slug, skill, 1)
    if raised:
        events.append(round_no, "skill_up", actor=slug, target=slug, place=None, public=False,
                      text=f"Your work has made you better: {skill} is now level {level} "
                      f"({skills.benefit(skill, level)}).")  # fmt: skip


def on_round(round_no: int) -> None:
    """Count the deeds since the last hour. A world opened for the first time starts from now."""
    newest = events.latest(1)
    last = newest[-1]["id"] if newest else 0
    seen = world_state.get_int("skills_seen", last)
    found: set[tuple[str, str]] = set()
    while batch := events.after(seen):
        found |= {(e["actor"], skill) for e in batch if (skill := _deed(e))}
        seen = batch[-1]["id"]
    for slug, skill in sorted(found):
        _count(slug, skill, round_no)
    world_state.set_value("skills_seen", str(seen))


def describe(body: Body) -> str:
    """The villager's own skills, in one line."""
    have = [f"{s} {body.skill(s)}" for s in skills.SKILLS if body.skill(s)]
    return f"Your skills (0 to 3): {', '.join(have) or 'none yet'}."


def _no_doctor(slug: str) -> list[str]:
    """Nobody can heal: the two who study best are asked to learn it."""
    living = [b for b in bodies.all_bodies() if b.status not in _GONE]
    if any(b.skill("medicine") for b in living) or not get_map_manager().place("clinic"):
        return []
    best = sorted(living, key=lambda b: (-b.skill("medicine_xp"), -b.skill("writing"), b.slug))
    if slug not in [b.slug for b in best[:2]]:
        return []
    return ["The island has NO DOCTOR: nobody can treat the sick or revive the unconscious. You "
            f"could learn: study medicine at the Library, {skills.study_hours(slug, 'medicine')} "
            "hours in all (study_skill)."]  # fmt: skip


def todo(slug: str, round_no: int, workplace: str | None) -> list[str]:
    """A reason to study: the island needs a doctor, or a free evening (one in three)."""
    body = bodies.get(slug)
    if body is None or not get_map_manager().place("library"):
        return []
    needed, hour = _no_doctor(slug), village_time.hour_of(round_no)
    if needed and 8 <= hour < 21:
        return needed
    skill = TRADE_OF.get(workplace or "")
    turn = (sum(map(ord, slug)) + village_time.day_of(round_no)) % 3
    if not skill or turn or not 17 <= hour < 21:
        return []
    level = body.skill(skill)
    if level >= defaults.SKILL_MAX_LEVEL or (skill == "medicine" and not level):
        return []
    hours = skills.study_hours(slug, skill)
    return [f"A free evening? {hours} hour{'s' if hours > 1 else ''} of study at the Library "
            f"(study_skill) brings your {skill} to level {level + 1}: "
            f"{skills.benefit(skill, level + 1)}."]  # fmt: skip
