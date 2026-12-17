"""The hunger to-do (doc 34, O9): when fullness is under 40, what the villager can eat now, where
there really is food to buy, and whether its cash pays for it."""

from __future__ import annotations

from app.foundation.database_service.repositories import bodies
from app.world.item_service.functions import food_sources, kitchen

__all__ = ["HUNGRY", "todo"]

HUNGRY = 40


def todo(slug: str, round_no: int) -> list[str]:
    body = bodies.get(slug)
    if body is None or body.is_dead or body.fullness >= HUNGRY:
        return []
    food = kitchen.pantry(slug)
    if food:
        held = ", ".join(f"{n} {k}" for k, n in food.items())
        return [f"You are hungry (fullness {body.fullness}). You have {held}: eat (eat with no "
                "item eats your most filling food)."]  # fmt: skip
    return [f"You are hungry (fullness {body.fullness}) and carry no food. "
            f"{food_sources.where(slug, round_no)}"]  # fmt: skip
