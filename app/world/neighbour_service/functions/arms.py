"""The M16s Altis gives in a war (the user's choice of 2026-12-23): they are kept at the Government
Hall, and the governor decides who carries one, if anyone. They are real items in the hall's
store, so they show on its card (the user's report of 2026-12-23). An older save kept only a
count: ``settle`` turns it into items once."""

from __future__ import annotations

from pydantic_ai import RunContext

from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import bodies, events, hall_store, town
from app.world.neighbour_service.functions import state as store

__all__ = ["TOOLS", "issue_arms", "settle", "todo"]


def settle() -> int:
    """Turn an older save's count of rifles into items in the hall. Returns how many it holds."""
    state = store.load("altis")
    if state.get("arms"):
        hall_store.put("m16", state["arms"])
        state["arms"] = 0
        store.save(state)
    return hall_store.count("m16")


async def issue_arms(ctx: RunContext[TurnRun], villager: str) -> str:
    """As governor: give one of the M16 rifles from Altis, kept at the Government Hall, to a
    villager. It kills whoever it is used on. You may also keep them locked away.

    Args:
        villager: who carries it (a first name).
    """
    run = ctx.deps
    if town.holder("mayor") != run.slug:
        raise Refused("Only the governor holds the key to the rifles.")
    if settle() <= 0:
        raise Refused("There are no rifles from Altis at the Government Hall.")
    slug = agents.slug_for(villager)
    body = bodies.get(slug) if slug else None
    if body is None or body.status == "dead":
        raise Refused(f"There is nobody called {villager} to give it to.")
    hall_store.take("m16", 1, slug)
    name = agents.name_of(slug)
    events.record(run, "arms_issued", f"Governor {agents.name_of(run.slug)} gives {name} an M16 "
                  "from Altis.", target=slug, data={"reach": "village"})  # fmt: skip
    left = hall_store.count("m16")
    return f"{name} carries an M16 now. {left} are left at the Government Hall."


def todo(slug: str) -> list[str]:
    if not store.active() or town.holder("mayor") != slug:
        return []
    left = settle()
    if not left:
        return []
    return [f"{left} M16 rifles from Altis are locked in the Government Hall. You decide who "
            "carries one (issue_arms there), or nobody."]  # fmt: skip


TOOLS = (
    ToolDef(issue_arms, tier="place", places=frozenset({"town_hall"}),
            needs=frozenset({"office:mayor"}), minutes=10),
)  # fmt: skip
