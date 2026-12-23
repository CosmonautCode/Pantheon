"""Kind deeds and repair (doc 05 section 9): hug, thank, apologise, forgive, avoid."""

from __future__ import annotations

from pydantic_ai import RunContext

from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import ANY_TURN, Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import bodies, events, social_links
from app.mind.relationship_service import get_relationship_manager
from app.sim.a2a_service.functions import common, feelings

__all__ = ["TOOLS", "apologise", "avoid", "forgive", "hug", "thank", "unavoid"]

HUG_FEELING = 20


def _me(run: TurnRun) -> str:
    return agents.name_of(run.slug).split()[0]


async def hug(ctx: RunContext[TurnRun], villager: str) -> str:
    """Hug a villager here (only someone you feel warmly about).

    Args:
        villager: Who you hug.
    """
    run = ctx.deps
    body = await common.reach(run, villager)
    if get_relationship_manager().row(body.slug)["feeling"] < HUG_FEELING:
        raise Refused(f"You are not close enough to {body.first_name} for a hug. Ask first.")
    common.aim(run, body)
    bodies.add_stats(run.slug, social=6, mood=3)
    bodies.add_stats(body.slug, social=6, mood=3)
    events.record(
        run, "hugged", f"{_me(run)} hugged {body.first_name}.", target=body.slug,
        data={"deed": "hugged"},
    )  # fmt: skip
    return f"You hug {body.first_name}."


async def thank(ctx: RunContext[TurnRun], villager: str, for_what: str) -> str:
    """Thank a villager here for something.

    Args:
        villager: Who you thank.
        for_what: What for.
    """
    run = ctx.deps
    body = await common.reach(run, villager)
    common.aim(run, body)
    bodies.add_stats(body.slug, social=3, mood=2)
    events.record(
        run, "thanked", f'{_me(run)} thanked {body.first_name} for {for_what.strip()}.',
        target=body.slug, data={"deed": "thanked", "line": f"Thank you for {for_what}."},
    )  # fmt: skip
    return f"You thank {body.first_name}."


async def apologise(ctx: RunContext[TurnRun], villager: str, for_what: str) -> str:
    """Apologise to a villager here. They may forgive you, or not.

    Args:
        villager: Who you apologise to.
        for_what: What you are sorry for.
    """
    run = ctx.deps
    body = await common.reach(run, villager)
    common.aim(run, body)
    events.record(
        run, "apologised", f'{_me(run)} apologised to {body.first_name} for {for_what.strip()}.',
        target=body.slug, data={"line": f"I am sorry for {for_what}."},
    )  # fmt: skip
    return f"You apologise to {body.first_name}."


async def forgive(ctx: RunContext[TurnRun], villager: str) -> str:
    """Forgive a villager. Trust mends a little and you both feel lighter.

    Args:
        villager: Who you forgive.
    """
    run = ctx.deps
    body = common.target(run, villager)
    feelings.deed(run.slug, body.slug, "apology_accepted", run.round, "I forgave them")
    bodies.add_stats(run.slug, mood=4)
    bodies.add_stats(body.slug, mood=4)
    events.record(
        run, "forgave", f"{_me(run)} forgave {body.first_name}.", target=body.slug,
        public=common.within_hearing(run, body),
    )  # fmt: skip
    return f"You forgive {body.first_name}."


async def avoid(ctx: RunContext[TurnRun], villager: str) -> str:
    """Stop reacting to a villager who bothers you. They are not told.

    Args:
        villager: Who you avoid.
    """
    body = common.target(ctx.deps, villager)
    social_links.avoid(ctx.deps.slug, body.slug)
    return f"You will not let {body.first_name} pull you into things."


async def unavoid(ctx: RunContext[TurnRun], villager: str) -> str:
    """Stop avoiding a villager.

    Args:
        villager: Who.
    """
    body = common.target(ctx.deps, villager)
    social_links.unavoid(ctx.deps.slug, body.slug)
    return f"You are open to {body.first_name} again."


TOOLS = (
    ToolDef(hug, minutes=1, kinds=ANY_TURN),
    ToolDef(thank, minutes=1, kinds=ANY_TURN),
    ToolDef(apologise, minutes=2, kinds=ANY_TURN),
    ToolDef(forgive, minutes=1, kinds=ANY_TURN),
    ToolDef(avoid, minutes=0),
    ToolDef(unavoid, minutes=0),
)
