"""Friends and family (plan 14 E18). Friends (trust and feeling above 70, both ways) hear
when the other faints, falls into debt or is sick. Couples whose romance passes 80 may marry:
they share a home, may pool their purse, and each is the other's next of kin."""

from __future__ import annotations

import json

from pydantic_ai import RunContext

from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import bodies, events, relationships, world_state
from app.sim.a2a_service.functions import common
from app.world.economy_service import get_economy_manager

__all__ = [
    "FRIEND",
    "ROMANCE",
    "TOOLS",
    "accept_marriage",
    "divorce",
    "draw_from_purse",
    "flags",
    "friends",
    "inherit",
    "propose_marriage",
    "share_purse",
    "spouse",
    "todo",
]

FRIEND, ROMANCE = 70, 80


def _regard(viewer: str, other: str) -> dict:
    with agents.use(viewer):
        return relationships.get(other) or {}


def _close(a: str, b: str, key: str, level: int) -> bool:
    return all(_regard(x, y).get(key, 0) > level for x, y in ((a, b), (b, a)))


def friends(slug: str) -> list[str]:
    others = [b.slug for b in bodies.all_bodies() if b.slug != slug and b.status != "faded"]
    return [
        o for o in others if _close(slug, o, "trust", FRIEND) and _close(slug, o, "feeling", FRIEND)
    ]


def _marriages() -> list[dict]:
    return json.loads(world_state.get("marriages") or "[]")


def _save(found: list[dict]) -> None:
    world_state.set_value("marriages", json.dumps(found))


def _mine(slug: str) -> dict | None:
    return next((m for m in _marriages() if slug in (m["a"], m["b"])), None)


def spouse(slug: str) -> str | None:
    found = _mine(slug)
    return (found["b"] if found["a"] == slug else found["a"]) if found else None


def _offers() -> dict[str, str]:
    return json.loads(world_state.get("marriage_offers") or "{}")


async def propose_marriage(ctx: RunContext[TurnRun], villager: str) -> str:
    """Ask someone here to marry you (you both need romance above 80).

    Args:
        villager: Who.
    """
    run = ctx.deps
    body = common.here(run, villager)
    if _mine(run.slug) or _mine(body.slug):
        raise Refused("One of you is already married.")
    if not _close(run.slug, body.slug, "romance", ROMANCE):
        raise Refused(f"You and {body.first_name} are not that close yet.")
    offers = _offers() | {body.slug: run.slug}
    world_state.set_value("marriage_offers", json.dumps(offers))
    events.record(
        run,
        "proposed_marriage",
        f"{agents.name_of(run.slug).split()[0]} asked {body.first_name} to marry them.",
        target=body.slug,
    )
    return f"You asked {body.first_name}. They answer with accept_marriage or by saying no."


async def accept_marriage(ctx: RunContext[TurnRun], villager: str) -> str:
    """Accept a proposal of marriage.

    Args:
        villager: Who asked you.
    """
    run = ctx.deps
    offers = _offers()
    asker = agents.slug_for(villager)
    if offers.get(run.slug) != asker:
        raise Refused(f"{villager} has not asked you.")
    offers.pop(run.slug)
    world_state.set_value("marriage_offers", json.dumps(offers))
    _save([*_marriages(), {"a": asker, "b": run.slug, "round": run.round, "pooled": False}])
    bodies.update(run.slug, home=bodies.get(asker).home)  # they share the asker's house
    events.record(
        run,
        "married",
        f"{agents.name_of(asker)} and {agents.name_of(run.slug)} are "
        "married. A wedding for the whole village!",
        target=asker,
        data={"reach": "village", "public_record": True, "deed": "hugged"},
    )
    return f"You are married to {agents.name_of(asker)}. You share a home now."


async def share_purse(ctx: RunContext[TurnRun]) -> str:
    """Pool your purse with your spouse: either of you may draw on the other's cash."""
    found = _marriages()
    mine = next((m for m in found if ctx.deps.slug in (m["a"], m["b"])), None)
    if mine is None:
        raise Refused("You are not married.")
    mine["pooled"] = True
    _save(found)
    return "Your purses are pooled."


async def draw_from_purse(ctx: RunContext[TurnRun], amount: int) -> str:
    """Take cash from your spouse's purse (when you pooled them).

    Args:
        amount: Pounds.
    """
    run = ctx.deps
    mine, partner = _mine(run.slug), spouse(run.slug)
    if not mine or not mine["pooled"] or not partner:
        raise Refused("You have no pooled purse.")
    take = min(max(0, amount), bodies.get(partner).credits)
    if take:
        get_economy_manager().transfer(partner, run.slug, take, "A shared purse")
    after = bodies.get(run.slug)
    return f"You take £{take} from the shared purse. You carry £{after.credits}."


async def divorce(ctx: RunContext[TurnRun]) -> str:
    """End your marriage at the Town Hall. Your cash together is split in half."""
    run = ctx.deps
    partner = spouse(run.slug)
    if partner is None:
        raise Refused("You are not married.")
    mine, theirs = bodies.get(run.slug).credits, bodies.get(partner).credits
    transfer = (mine - theirs + 1) // 2 if mine > theirs else (theirs - mine) // 2
    if transfer:
        payer, payee = (run.slug, partner) if mine > theirs else (partner, run.slug)
        get_economy_manager().transfer(payer, payee, transfer, "A divorce settlement")
    for slug in (run.slug, partner):  # each goes back to their own house
        bodies.update(slug, home=agents.profile(slug).home)
    _save([m for m in _marriages() if run.slug not in (m["a"], m["b"])])
    events.record(
        run,
        "divorced",
        f"{agents.name_of(run.slug)} and {agents.name_of(partner)} divorced.",
        target=partner,
        data={"reach": "village", "public_record": True},
    )
    return "You are divorced. Your purse was split in half."


def inherit(round_no: int) -> None:
    """A villager who died leaves their cash to their spouse; the marriage ends."""
    found = _marriages()
    for m in found:
        for dead, heir in ((m["a"], m["b"]), (m["b"], m["a"])):
            body = bodies.get(dead)
            if body and body.status == "faded" and body.credits:
                get_economy_manager().transfer(dead, heir, body.credits, "An inheritance")
                events.append(
                    round_no,
                    "inherited",
                    actor=heir,
                    target=dead,
                    text=f"{agents.name_of(heir)} inherits from {agents.name_of(dead)}.",
                    data={"reach": "village"},
                )
    _save(
        [
            m
            for m in found
            if all(bodies.get(s) and bodies.get(s).status != "faded" for s in (m["a"], m["b"]))
        ]
    )


def todo(slug: str) -> list[str]:
    lines = []
    partner = spouse(slug)
    close = ([partner] if partner else []) + [f for f in friends(slug) if f != partner][:4]
    for other in close:
        body = bodies.get(other)
        if body is None:
            continue
        who = ("Your spouse " if other == partner else "Your friend ") + body.first_name
        if body.status == "unconscious":
            lines.append(f"{who} is unconscious at {body.place.replace('_', ' ')}.")
        elif body.sick or body.credits < 3:
            lines.append(f"{who} is {'sick' if body.sick else 'nearly broke'}.")
    if _offers().get(slug):
        lines.append(f"{agents.name_of(_offers()[slug])} asked you to marry them.")
    return lines[:3]


def flags(run: TurnRun) -> set[str]:
    found = {"married"} if _mine(run.slug) else set()
    return found | ({"marriage_offered"} if _offers().get(run.slug) else set())


TOOLS = (
    ToolDef(propose_marriage, minutes=5),
    ToolDef(accept_marriage, tier="situational", needs=frozenset({"marriage_offered"}), minutes=5),
    ToolDef(share_purse, tier="situational", needs=frozenset({"married"}), minutes=1),
    ToolDef(draw_from_purse, tier="situational", needs=frozenset({"married"}), minutes=1),
    ToolDef(
        divorce,
        tier="place",
        places=frozenset({"town_hall"}),
        needs=frozenset({"married"}),
        minutes=15,
    ),
)
