"""Skills 0 to 3 (doc 04). Practice points sit in the skills map as ``<skill>_xp``."""

from __future__ import annotations

from app import defaults
from app.foundation.common_service.models.tools import Refused
from app.foundation.database_service.repositories import bodies

__all__ = ["MAX_LEVEL", "SKILLS", "XP_PER_LEVEL", "practise"]

SKILLS = ("medicine", "farming", "crafting", "cooking", "writing", "trading")
MAX_LEVEL, XP_PER_LEVEL = defaults.SKILL_MAX_LEVEL, defaults.SKILL_XP_PER_LEVEL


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
    if level >= MAX_LEVEL:
        raise Refused(f"You already master {skill}.")
    xp = int(skills.get(f"{skill}_xp", 0)) + points
    raised = xp >= XP_PER_LEVEL
    if raised:
        level, xp = level + 1, xp - XP_PER_LEVEL
    skills[skill], skills[f"{skill}_xp"] = level, xp
    bodies.update(slug, skills=skills)
    return level, raised
