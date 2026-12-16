"""The hunger to-do (doc 34, O9): when fullness is under 40, what the villager can eat now, where
to eat and at what price, and how many meals its cash buys."""

from __future__ import annotations

from app.foundation.common_service import village_time
from app.foundation.database_service.repositories import bodies, world_state
from app.world.economy_service import get_economy_manager
from app.world.item_service.functions import kitchen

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
    price = world_state.get_int("meal_cost", 0) or int(get_economy_manager().rules()["meal"])
    hour = village_time.hour_of(round_no)
    where = (f"the Kettle serves a hot meal for €{price} until 20:00" if 6 <= hour < 20
             else "the Kettle is shut; the Market sells bread and fish until 22:00")  # fmt: skip
    meals = body.credits // max(1, price)
    can = f"your €{body.credits} buys {meals} meals" if meals else "you cannot pay for a meal"
    return [f"You are hungry (fullness {body.fullness}) and carry no food: {where}, and {can}. "
            "With no money, ask someone for food or look for paid work."]  # fmt: skip
