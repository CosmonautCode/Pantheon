"""A body's state in words and numbers, for the "where" layer and ``check_self``."""

from __future__ import annotations

from app import defaults
from app.foundation.database_service.models import Body
from app.world.needs_service.functions import cold

__all__ = ["NEAR_DEATH", "describe", "urgent"]

NEAR_DEATH = 20  # below this health the villager is warned (doc 24)


def _word(value: int, words: tuple[str, str, str, str]) -> str:
    if value < 15:
        return words[0]
    if value < 35:
        return words[1]
    if value < 70:
        return words[2]
    return words[3]


def describe(body: Body) -> str:
    parts = [
        f"health {body.health} ({_word(body.health, ('dying', 'hurt', 'unwell', 'well'))})",
        f"energy {body.energy} ({_word(body.energy, ('exhausted', 'tired', 'fine', 'rested'))})",
        f"fullness {body.fullness} "
        f"({_word(body.fullness, ('starving', 'hungry', 'peckish', 'full'))})",
        f"mood {body.mood} ({_word(body.mood, ('miserable', 'low', 'steady', 'happy'))})",
        f"social {body.social} "
        f"({_word(body.social, ('lonely', 'a bit alone', 'fine', 'close to people'))})",
        f"cash €{body.credits}",
    ]
    text = "You: " + ", ".join(parts) + "."
    text += cold.describe(body)  # plan 39: nothing unless it matters
    if body.health < NEAR_DEATH:
        text += " You are close to death. At health 0 you die, and death is final."
    if body.sick:
        text += " You are sick: the Clinic can treat you."
    if body.status == "awake" and body.energy < defaults.LOW_ENERGY:
        text += " You are exhausted. Go home and sleep now, or you will faint."
    return text


def urgent(body: Body) -> bool:
    return body.health < NEAR_DEATH or body.fullness < 10 or body.energy < 10 or (
        body.warmth < cold.FREEZING
    )
