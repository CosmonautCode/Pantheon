"""Carrying and burying the dead (doc 24).

A villager who dies lies where they fell. Anyone awake there may carry the body to the
Graveyard, and anyone at the Graveyard may bury it. Neither costs energy: carrying takes the
walk's time and burying takes 20 minutes. A burial by the Graveyard's keeper (Agnes) counts as
a shift of her work, so the Treasury pays it.
"""

from __future__ import annotations

from pydantic_ai import RunContext

from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import Refused, ToolDef, TurnRun
from app.foundation.database_service.models import Body
from app.foundation.database_service.repositories import bodies, events
from app.world.map_service import get_map_manager
from app.world.work_service.functions import tools as work_tools

__all__ = ["BODY_HERE", "GRAVEYARD", "TOOLS", "bury", "carry_body", "flags", "keeper", "todo"]

GRAVEYARD = "graveyard"
BODY_HERE = "body_here"  # the turn flag that offers carry_body and bury


def keeper() -> str | None:
    """The villager whose workplace the Graveyard is."""
    return next((s for s, place in work_tools.WORKPLACES.items() if place == GRAVEYARD), None)


def _body_here(run: TurnRun, villager: str) -> Body:
    slug = agents.slug_for(villager)
    found = bodies.get(slug) if slug else None
    lying = [b.first_name for b in bodies.dead_at(run.place)]
    if found is None or not found.is_dead or found.is_buried or found.place != run.place:
        here = ", ".join(lying) or "nobody"
        raise Refused(f"There is no unburied body of {villager} here. Bodies here: {here}.")
    return found


async def carry_body(ctx: RunContext[TurnRun], villager: str) -> str:
    """Carry the body of someone who has died to the Graveyard. It takes the walk's time and
    no energy.

    Args:
        villager: Whose body you carry.
    """
    run = ctx.deps
    dead = _body_here(run, villager)
    if run.place == GRAVEYARD:
        raise Refused(f"{dead.first_name}'s body is already at the Graveyard. Bury it here.")
    minutes = get_map_manager().walk_minutes(run.place, GRAVEYARD)
    run.spend(minutes)
    origin = run.place
    bodies.update(dead.slug, place=GRAVEYARD)
    bodies.update(run.slug, place=GRAVEYARD, place_since=run.round)
    run.place = GRAVEYARD
    me = agents.name_of(run.slug).split()[0]
    text = f"{me} carried {dead.first_name}'s body to the Graveyard."
    events.record(run, "carried_body", text, target=dead.slug,
                  data={"from": origin, "to": GRAVEYARD, "minutes": minutes})  # fmt: skip
    return (
        f"You carry {dead.first_name}'s body to the Graveyard ({minutes} minutes). "
        "You can bury it here on your next turn."
    )  # the turn's tools are fixed at its start


async def bury(ctx: RunContext[TurnRun], villager: str) -> str:
    """Bury the body of someone who has died, here at the Graveyard. It takes no energy.

    Args:
        villager: Whom you bury.
    """
    run = ctx.deps
    if run.place != GRAVEYARD:
        raise Refused("The dead are buried at the Graveyard. Carry the body there first.")
    dead = _body_here(run, villager)
    bodies.update(dead.slug, buried_round=run.round)
    me = agents.name_of(run.slug).split()[0]
    events.record(run, "buried", f"{me} buried {dead.name}. A headstone stands at the Graveyard.",
                  target=dead.slug, data={"reach": "village", "public_record": True})  # fmt: skip
    if run.slug == keeper():  # the keeper's job: it counts as a shift, paid at 18:00
        events.record(run, "worked", f"{me} dug {dead.first_name}'s grave.",
                      data={"pay": 0, "employer": None, "burial": dead.slug})  # fmt: skip
    return f"You bury {dead.name}. A headstone now marks the grave."


def flags(run: TurnRun) -> set[str]:
    return {BODY_HERE} if bodies.dead_at(run.place) else set()


def todo(slug: str) -> list[str]:
    """The keeper is reminded of every body that waits for burial."""
    if slug != keeper():
        return []
    waiting = [b for b in bodies.all_bodies() if b.is_dead and not b.is_buried]
    return [f"{b.first_name}'s body waits to be buried (at {b.place.replace('_', ' ')})."
            for b in waiting]  # fmt: skip


TOOLS = (
    ToolDef(carry_body, tier="situational", needs=frozenset({BODY_HERE}), minutes=0),
    ToolDef(bury, tier="situational", needs=frozenset({BODY_HERE}), minutes=20),
)
