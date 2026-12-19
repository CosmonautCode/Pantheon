"""Sharing a house (doc 34 section 3). A villager with no home offers a resident money to share
its house; the resident answers with ``accept`` or ``decline`` (the offer tools). On accept the
money moves and the newcomer moves in; the house's upkeep is then split between them."""

from __future__ import annotations

from pydantic_ai import RunContext

from app.foundation.common_service.models.tools import ANY_TURN, Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import bodies, events, offers
from app.sim.a2a_service.functions import common, goods
from app.world.village_service import get_village_manager

__all__ = ["NOTE", "TOOLS", "ask_to_share_home", "flags", "on_accept", "todo"]

NOTE = "share_home"
LIFETIME, LEAVE_AFTER, HINT = 6, 48, 7


async def ask_to_share_home(ctx: RunContext[TurnRun], villager: str, euros: int) -> str:
    """You have no home: offer a villager here money to share their house. They accept or
    decline; the house's upkeep is then split between you.

    Args:
        villager: Who you ask (they must have a house).
        euros: What you offer them, e.g. 7.
    """
    run = ctx.deps
    me, body = bodies.get(run.slug), common.here(run, villager)
    if me is None or me.home:
        raise Refused("You have a home.")
    if not body.home:
        raise Refused(f"{body.first_name} has no house to share.")
    if euros < 1 or me.credits < euros:
        raise Refused(f"Offer an amount you have (you have €{me.credits}).")
    given = {"credits": int(euros)}
    goods.hold(run.slug, given)
    offer_id = offers.create(run.slug, body.slug, given, {}, NOTE, run.round,
                             run.round + LIFETIME)  # fmt: skip
    events.record(run, "offered", f"{me.first_name} offered {body.first_name} €{euros} to share "
                  f"{body.first_name}'s house; the upkeep is then split.", target=body.slug,
                  data={"offer": offer_id})  # fmt: skip
    return f"Offer #{offer_id} is made. {body.first_name} may accept or decline."


def on_accept(found: dict, accepter: str, round_no: int) -> str:
    """After an accepted offer: a share offer moves the giver into the accepter's house."""
    if found.get("note") != NOTE:
        return ""
    home = bodies.get(accepter).home
    get_village_manager().move_in(found["from_slug"], home, round_no)
    return f" They now share {bodies.get(accepter).first_name}'s house."


def flags(run: TurnRun) -> set[str]:
    body = bodies.get(run.slug)
    return {"homeless"} if body is not None and not body.home and not body.is_dead else set()


def todo(slug: str) -> list[str]:
    body = bodies.get(slug)
    if body is None or body.home or body.is_dead:
        return []
    village = get_village_manager()
    since = village.homeless().get(slug, village.current_round())
    left = max(0, LEAVE_AFTER - (village.current_round() - since))
    return [f"You have no home, and no house is empty. Ask a villager to share theirs "
            f"(ask_to_share_home, about €{HINT}), or you leave the island on the boat in "
            f"{left} hours."]  # fmt: skip


_HOMELESS = frozenset({"homeless"})
TOOLS = (
    ToolDef(ask_to_share_home, tier="situational", needs=_HOMELESS, minutes=2, kinds=ANY_TURN),
)
