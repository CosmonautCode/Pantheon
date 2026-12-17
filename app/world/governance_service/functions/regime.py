"""The regime (plan 14 E16): democracy, emergency rule (elections suspended by a vote) or
dictatorship (declared by the governor alone). A petition signed by more than the set share of
the living forces an election and restores democracy, whatever the governor wants."""

from __future__ import annotations

import json

from pydantic_ai import RunContext

from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import bodies, events, town, world_state
from app.mind.relationship_service import get_relationship_manager
from app.world.governance_service.functions import elections, nation, vote_rules
from app.world.map_service import get_map_manager

__all__ = [
    "DECREE_TRUST",
    "TOOLS",
    "arrest",
    "declare_dictatorship",
    "declare_emergency",
    "end_emergency",
    "flags",
    "get",
    "set_regime",
    "sign_petition",
]

DECREE_TRUST, ARREST_TRUST, ARREST_HOURS = -15, -10, 12
_MAYOR, _DICTATOR = frozenset({"office:mayor"}), frozenset({"dictator"})


def get() -> str:
    return str(nation.get().get("regime", "democracy"))


def set_regime(regime: str) -> None:
    nation.set_value("regime", regime)
    _hall_all_hours(regime != "democracy" or bool(nation.get().get("emergency")))
    if regime == "democracy":
        world_state.set_value("petition", "[]")


def _hall_all_hours(on: bool) -> None:
    """In an emergency the Government Hall never closes; afterwards it keeps its own hours."""
    maps = get_map_manager()
    if on:
        maps.set_hours("town_hall", None)
    else:
        maps.reset_hours("town_hall")


async def declare_emergency(ctx: RunContext[TurnRun], reason: str) -> str:
    """As governor: declare a state of emergency. The Government Hall stays open day and night until
    you end it. Elections are not affected.

    Args:
        reason: What the emergency is.
    """
    run = ctx.deps
    nation.set_value("emergency", reason.strip() or "an emergency")
    _hall_all_hours(True)
    events.record(
        run,
        "decree",
        f"Governor {agents.name_of(run.slug)} declared a state of "
        f"emergency: {reason.strip()} The Government Hall is open day and night.",
        data={"reach": "village", "public_record": True},
    )
    return "A state of emergency is declared. The Government Hall is open day and night."


async def end_emergency(ctx: RunContext[TurnRun]) -> str:
    """As governor: end the state of emergency. The Government Hall returns to its usual hours."""
    run = ctx.deps
    nation.set_value("emergency", None)
    _hall_all_hours(get() != "democracy")
    events.record(
        run,
        "decree",
        f"Governor {agents.name_of(run.slug)} ended the state of emergency.",
        data={"reach": "village", "public_record": True},
    )
    return "The emergency is over."


def _everyone_trusts_less(slug: str, amount: int, why: str, round_no: int) -> None:
    rel = get_relationship_manager()
    for body in bodies.all_bodies():
        if body.slug != slug and not body.is_dead and body.slug in agents.slugs():
            with agents.use(body.slug):
                rel.apply(slug, amount, amount, kind="regime", reason=why, round_no=round_no)


async def declare_dictatorship(ctx: RunContext[TurnRun], reason: str) -> str:
    """As governor: rule by decree. Elections stop; the village trusts you much less; a petition
    of more than half the village can still force an election.

    Args:
        reason: What you tell the village.
    """
    run = ctx.deps
    if not vote_rules.get()["decrees_allowed"]:
        raise Refused("The constitution does not allow rule by decree.")
    if get() == "dictatorship":
        raise Refused("You already rule by decree.")
    set_regime("dictatorship")
    _everyone_trusts_less(run.slug, DECREE_TRUST, "declared a dictatorship", run.round)
    events.record(
        run,
        "decree",
        f"Governor {agents.name_of(run.slug)} declared a dictatorship: "
        f"{reason.strip()} Elections are suspended.",
        data={"reach": "village", "public_record": True},
    )
    return "You rule by decree. Elections are suspended."


async def arrest(ctx: RunContext[TurnRun], villager: str, reason: str) -> str:
    """As dictator: detain someone for 12 hours (for example a petition organiser).

    Args:
        villager: Who.
        reason: The charge you give.
    """
    run = ctx.deps
    slug = agents.slug_for(villager)
    if slug is None or slug == run.slug:
        raise Refused(f"There is nobody called {villager} to arrest.")
    bodies.update(
        slug, status="detained", status_until=run.round + ARREST_HOURS,
        place=get_map_manager().or_fallback("watch_house"),
    )
    with agents.use(slug):
        get_relationship_manager().apply(
            run.slug, ARREST_TRUST, -30, kind="regime", reason="arrested me", round_no=run.round
        )
    events.record(
        run,
        "arrested",
        f"Governor {agents.name_of(run.slug)} had {agents.name_of(slug)} detained: "
        f"{reason.strip()}",
        target=slug,
        data={"reach": "village", "public_record": True},
    )
    return f"{agents.name_of(slug)} is detained for {ARREST_HOURS} hours."


async def sign_petition(ctx: RunContext[TurnRun]) -> str:
    """Sign the petition at the Square to force an election and restore democracy."""
    run = ctx.deps
    if town.laws_of("votes_suspended"):  # doc 34
        raise Refused("Votes are suspended by decree: petitions are not allowed.")
    if get() == "democracy":
        raise Refused("There is nothing to petition for: elections run as normal.")
    signed = set(json.loads(world_state.get("petition") or "[]")) | {run.slug}
    world_state.set_value("petition", json.dumps(sorted(signed)))
    living = bodies.living()
    need = len(living) * float(vote_rules.get()["petition_share"])
    name = agents.name_of(run.slug).split()[0]
    text = f"{name} signed the petition for elections ({len(signed)} signed)."
    events.record(run, "petition_signed", text, data={"reach": "village"})
    if len(signed) > need:
        set_regime("democracy")
        elections.open_election(run.round, "the petition succeeded")
        return "Your name tips it: democracy is restored and an election is open."
    return f"Signed. {len(signed)} have signed; more than {int(need)} are needed."


def flags(run: TurnRun) -> set[str]:
    return {"dictator"} if get() == "dictatorship" and town.holder("mayor") == run.slug else set()


_SQUARE = frozenset({"square"})
TOOLS = (
    ToolDef(declare_dictatorship, tier="situational", needs=_MAYOR, minutes=5),
    ToolDef(declare_emergency, tier="situational", needs=_MAYOR, minutes=5),
    ToolDef(end_emergency, tier="situational", needs=_MAYOR, minutes=5),
    ToolDef(arrest, tier="situational", needs=_DICTATOR, minutes=10),
    ToolDef(sign_petition, tier="place", places=_SQUARE, minutes=2),
)
