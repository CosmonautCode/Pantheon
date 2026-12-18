"""The governor's own powers (decision D): small changes alone, bigger ones by vote."""

from __future__ import annotations

from pydantic_ai import RunContext

from app import defaults
from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import events, town
from app.world.economy_service import get_economy_manager
from app.world.governance_service.functions import budget, council, nation, seats

__all__ = [
    "MAX_CUSTOMS", "NAME_MAX", "TOOLS", "appoint", "rename_nation", "set_customs", "set_tax",
    "spend_treasury",
]  # fmt: skip

_MAYOR = frozenset({"office:mayor"})
MAX_CUSTOMS = 20
NAME_MAX = 40


def _me(run: TurnRun) -> str:
    return agents.name_of(run.slug)


async def set_tax(ctx: RunContext[TurnRun], percent: int, reason: str) -> str:
    """As governor: set the tax on wages, 0 to 10%. More than 10% needs a vote (a law proposal).

    Args:
        percent: The new tax rate, 0 to 10.
        reason: Why, in a sentence the village will read.
    """
    run = ctx.deps
    if not 0 <= percent <= defaults.MAX_SOLO_TAX:
        raise Refused("Alone you may set 0 to 10%. For more, propose a law at the Government Hall.")
    nation.set_value("tax_rate", percent)
    events.record(
        run,
        "tax_set",
        f"Governor {_me(run)} set the wage tax to {percent}%: {reason}",
        data={"reach": "village", "public_record": True},
    )
    return f"The wage tax is now {percent}%."


async def set_customs(ctx: RunContext[TurnRun], imports: int, exports: int, reason: str) -> str:
    """As governor: set customs duty on the boat's trade, 0 to 20% each. More needs a vote.

    Args:
        imports: Percent on goods bought from the boat.
        exports: Percent on goods sold to the boat.
        reason: Why, in a sentence the village will read.
    """
    run = ctx.deps
    if not (0 <= imports <= MAX_CUSTOMS and 0 <= exports <= MAX_CUSTOMS):
        raise Refused(f"Alone you may set 0 to {MAX_CUSTOMS}% each.")
    get_economy_manager().set_rules(import_duty=imports, export_duty=exports)
    events.record(
        run,
        "tax_set",
        f"Governor {_me(run)} set customs to {imports}% on imports and "
        f"{exports}% on exports: {reason}",
        data={"reach": "village", "public_record": True},
    )
    return f"Customs: {imports}% on imports, {exports}% on exports."


async def spend_treasury(ctx: RunContext[TurnRun], villager: str, amount: int, reason: str) -> str:
    """As governor: pay up to €20 from the Treasury to a villager or cause. More needs a vote.

    Args:
        villager: Who is paid.
        amount: Euros, 1 to 20.
        reason: What it is for.
    """
    run = ctx.deps
    slug = agents.slug_for(villager)
    if slug is None:
        raise Refused(f"There is nobody called {villager}.")
    if not 1 <= amount <= defaults.MAX_SOLO_SPEND:
        raise Refused(
            "Alone you may spend €1 to €20. For more, propose a fund at the Government Hall."
        )
    economy = get_economy_manager()
    budget.charge("aid", amount, run.round, bool(council.members()))
    economy.treasury_add(-amount)
    economy.earn(slug, amount)
    events.record(
        run,
        "treasury_spent",
        f"Governor {_me(run)} paid {agents.name_of(slug)} €{amount} from the Treasury: {reason}",
        target=slug,
        data={"reach": "village", "public_record": True},
    )
    return f"Paid €{amount}. The Treasury holds €{economy.treasury()}."


async def appoint(ctx: RunContext[TurnRun], office: str, villager: str) -> str:
    """As governor: appoint the constable or the treasurer. One villager holds one seat.

    Args:
        office: constable or treasurer.
        villager: Who gets the office.
    """
    run = ctx.deps
    office = office.strip().lower()
    slug = agents.slug_for(villager)
    if office not in ("constable", "treasurer") or slug is None:
        raise Refused("Appoint a constable or a treasurer, by name.")
    held = [o for o in seats.held_by(slug) if o != office]
    if held:
        raise Refused(f"{agents.name_of(slug)} is already {seats.title(held[0])}. One villager "
                      "holds one seat: choose someone else.")  # fmt: skip
    town.set_office(office, slug, run.round)
    events.record(
        run,
        "appointed",
        f"Governor {_me(run)} appointed {agents.name_of(slug)} as {office}.",
        target=slug,
        data={"reach": "village", "public_record": True},
    )
    return f"{agents.name_of(slug)} is now {office}."


async def rename_nation(ctx: RunContext[TurnRun], name: str, reason: str) -> str:
    """As governor: give the nation a new name (for example "Kingdom of Lemonos").

    Args:
        name: The new name, 3 to 40 letters.
        reason: Why, in a sentence the village will read.
    """
    run, new = ctx.deps, " ".join(name.split())
    if not 3 <= len(new) <= NAME_MAX:
        raise Refused(f"A nation's name has 3 to {NAME_MAX} letters.")
    old = nation.get()["name"]
    nation.set_value("name", new)
    events.record(
        run,
        "nation_renamed",
        f"Governor {_me(run)} renamed the {old} to the {new}: {reason}",
        data={"reach": "village", "public_record": True, "old": old, "new": new},
    )
    return f"The nation is now the {new}."


TOOLS = (
    ToolDef(set_tax, tier="situational", needs=_MAYOR, minutes=5),
    ToolDef(spend_treasury, tier="situational", needs=_MAYOR, minutes=5),
    ToolDef(set_customs, tier="situational", needs=_MAYOR, minutes=5),
    ToolDef(appoint, tier="situational", needs=_MAYOR, minutes=5),
    ToolDef(rename_nation, tier="situational", needs=_MAYOR, minutes=5),
)
