"""Reviving the unconscious at the Clinic: a doctor's dose of medicine wakes a patient."""

from __future__ import annotations

from pydantic_ai import RunContext

from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import bodies, events, items
from app.world.item_service import get_item_manager
from app.world.needs_service import get_needs_manager

__all__ = ["REVIVE_HEALTH", "TOOLS", "revive"]

REVIVE_HEALTH = 30  # a collapsed patient must be treated up to this before a revive works


async def revive(ctx: RunContext[TurnRun], villager: str) -> str:
    """Wake an unconscious patient here with a dose of medicine (needs Medicine skill and one
    medicine item). The patient wakes with energy +20 and health +5.

    Args:
        villager: Your unconscious patient.
    """
    run = ctx.deps
    me = bodies.get(run.slug)
    slug = agents.slug_for(villager)
    patient = bodies.get(slug) if slug else None
    if me is None or patient is None or slug == run.slug or patient.place != run.place:
        raise Refused(f"{villager} is not here.")
    if me.skill("medicine") < 1:
        raise Refused("Only someone with Medicine skill can revive a patient.")
    if patient.is_dead:
        raise Refused(f"{patient.first_name} is dead. Nobody comes back from that.")
    if patient.status != "unconscious":
        raise Refused(f"{patient.first_name} is not unconscious.")
    collapsed = patient.status_until is not None
    if collapsed and patient.health < REVIVE_HEALTH:
        raise Refused(
            f"{patient.first_name} collapsed and is too weak to wake (health {patient.health}). "
            f"Treat them up to health {REVIVE_HEALTH} first."
        )
    dose = get_item_manager().take(run.slug, "medicine")  # refuses when you carry none
    items.move(dose, None, "gone")
    bodies.update(patient.slug, status="awake", status_until=None)
    get_needs_manager().start_sick_leave(patient.slug, run.round)
    after = bodies.add_stats(patient.slug, energy=20, health=5)
    events.record(run, "treated", f"{me.first_name} revived {patient.first_name}.",
                  target=patient.slug, data={"deed": "treated", "revived": True})  # fmt: skip
    return (
        f"{patient.first_name} opens their eyes. Energy {after.energy}, health {after.health}. "
        "You used one medicine."
    )


TOOLS = (
    ToolDef(revive, tier="place", places=frozenset({"clinic"}), minutes=20,
            needs=frozenset({"skill:medicine"})),
)  # fmt: skip
