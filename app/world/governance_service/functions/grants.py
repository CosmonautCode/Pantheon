"""Grants from the Treasury, and money paid into it (the user's report of 2026-12-23). A grant to
one villager can be proposed once a village day, so the same request cannot drain the Treasury
three times over. Anyone may pay their own money into the Treasury, and a governor who carries
money while the Treasury runs dry is told they can.
"""

from __future__ import annotations

from pydantic_ai import RunContext

from app.foundation.common_service import agents, village_time
from app.foundation.common_service.models.tools import Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import bodies, events, town
from app.world.economy_service import get_economy_manager

__all__ = ["LOW", "TOOLS", "check_once", "pay_into_treasury", "todo"]

LOW, SPARE = 150, 100  # a Treasury below this is low; a governor carrying this much is told


def check_once(villager: str | None, round_no: int) -> None:
    """Refuse a second grant to the same villager on the same day."""
    if not villager:
        return
    day = village_time.day_of(round_no)
    for found in town.proposals(limit=200):
        same = found["kind"] == "fund" and found["details"].get("villager") == villager
        if same and village_time.day_of(found["opened_round"]) == day:
            raise Refused(f"A grant to {agents.name_of(villager)} was proposed today already "
                          f"(#{found['id']}). One a day for each villager.")  # fmt: skip


async def pay_into_treasury(ctx: RunContext[TurnRun], amount: int) -> str:
    """Pay some of your own money into the Treasury, for the village to spend.

    Args:
        amount: How many euros.
    """
    run = ctx.deps
    if amount < 1:
        raise Refused("Pay at least €1.")
    economy = get_economy_manager()
    economy.pay(run.slug, "treasury", int(amount), "A gift to the Treasury")
    events.record(run, "paid_treasury", f"{agents.name_of(run.slug)} paid €{amount} of their own "
                  "money into the Treasury.", data={"reach": "village", "public_record": True})
    return f"Paid. The Treasury holds €{economy.treasury()}."


def todo(slug: str) -> list[str]:
    body, held = bodies.get(slug), get_economy_manager().treasury()
    if town.holder("mayor") != slug or body is None or held >= LOW or body.credits < SPARE:
        return []
    return [f"The Treasury holds only €{held}, and you carry €{body.credits} of your own. You "
            "could pay some of it in (pay_into_treasury) instead of asking others."]


TOOLS = (ToolDef(pay_into_treasury, minutes=5),)
