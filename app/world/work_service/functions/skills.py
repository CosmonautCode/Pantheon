"""Skills 0 to 3 (doc 04, doc 36). What each level brings, and the practice that raises it.

Practice points sit in the skills map as ``<skill>_xp``. Level 1 takes ``SKILL_XP_PER_LEVEL``
points, level 2 twice that, and level 3 three times that. An hour of study gives ``STUDY``
points and a lesson gives ``LESSON``; doing the work gives much less (``learning.py``).
"""

from __future__ import annotations

from app import defaults
from app.foundation.common_service.models.tools import Refused
from app.foundation.database_service.repositories import bodies

__all__ = ["BENEFITS", "LESSON", "SKILLS", "STUDY", "benefit", "practise", "study_hours"]

STUDY, LESSON = 2, 3
BENEFITS = {  # skill: what level 1, 2 and 3 bring
    "medicine": ("you can treat the sick, revive the unconscious and work at the Clinic",
                 "your treatment heals more", "your treatment heals the most"),
    "farming": ("an extra apple at each harvest", "an extra crop from each Farm shift",
                "two extra crops from each Farm shift"),
    "crafting": ("your repairs restore more", "an extra part from each Workshop shift",
                 "two extra parts from each Workshop shift"),
    "cooking": ("two portions from each dish you cook", "often a third portion",
                "always a third portion"),
    "writing": ("readers pay €2 for your articles", "your articles also lift readers' mood",
                "readers pay €3 for your articles"),
    "trading": ("no fee to list goods at the Market", "€1 off what you buy at the stall",
                "the boat pays you more for exports"),
}  # fmt: skip
SKILLS = tuple(BENEFITS)


def benefit(skill: str, level: int) -> str:
    """What ``level`` brings (the Overseer may allow more levels than are listed)."""
    return BENEFITS[skill][min(level, len(BENEFITS[skill])) - 1]


def _needed(level: int) -> int:
    """Points from ``level`` to the next."""
    return defaults.SKILL_XP_PER_LEVEL * (level + 1)


def study_hours(slug: str, skill: str) -> int:
    """Hours at the Library until the next level."""
    body = bodies.get(slug)
    left = _needed(body.skill(skill)) - body.skill(f"{skill}_xp")
    return max(1, -(-left // STUDY))


def practise(slug: str, skill: str, points: int) -> tuple[int, bool]:
    """Add practice. Returns the level and whether it went up."""
    skill = skill.strip().lower()
    if skill not in SKILLS:
        raise Refused(f"Skills are: {', '.join(SKILLS)}.")
    body = bodies.get(slug)
    if body is None:
        raise Refused("You are not in the world.")
    skills = dict(body.skills)
    level = int(skills.get(skill, 0))
    if level >= defaults.SKILL_MAX_LEVEL:
        raise Refused(f"You already master {skill}.")
    xp = int(skills.get(f"{skill}_xp", 0)) + points
    raised = xp >= _needed(level)
    if raised:
        level, xp = level + 1, xp - _needed(level)
    skills[skill], skills[f"{skill}_xp"] = level, xp
    bodies.update(slug, skills=skills)
    return level, raised
