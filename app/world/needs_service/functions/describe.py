"""A body's state in words and numbers, for the "where" layer and ``check_self``."""

from __future__ import annotations

from app.foundation.database_service.models import Body
from app.world.needs_service.functions import needs_rules

__all__ = ["describe", "urgent"]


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
        f"cash £{body.credits}",
    ]
    text = "You: " + ", ".join(parts) + "."
    if body.sick:
        text += " You are sick: the Clinic can treat you."
    if body.status == "awake" and body.energy < needs_rules.LOW_ENERGY:
        text += " You are exhausted. Go home and sleep now, or you will faint."
    return text


def urgent(body: Body) -> bool:
    return body.health < 20 or body.fullness < 10 or body.energy < 10
