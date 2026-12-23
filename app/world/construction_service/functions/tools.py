"""Building tools (doc 35 section 2): the foreman picks the site, anyone delivers materials and
works at the site for the contract's wage. Offered only while a contract is open. Delivering and
building are offered anywhere while a site is being built, not only to a villager who starts the
hour at it (the user's report of 2026-12-23): a villager who walks to the site during the hour
can use them at once. Away from a site they say where the sites are."""

from __future__ import annotations

from pydantic_ai import RunContext

from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import bodies, events, items
from app.world.construction_service.functions import (
    contracts,
    kinds,
    overlap,
    payments,
    place_add,
    site_names,
)

__all__ = [
    "TOOLS", "build_here", "buildable_places", "check_contracts", "choose_site",
    "deliver_materials", "flags", "todo",
]  # fmt: skip


def _first(slug: str) -> str:
    return agents.name_of(slug).split()[0]


def _here(run: TurnRun) -> dict:
    found = next((c for c in contracts.active() if c["site"] == run.place), None)
    if found is None:
        where = [f"{site_names.name(c)} ({c['chosen']['name']})" if c.get("chosen")
                 else site_names.name(c) for c in contracts.active() if c["site"]]  # fmt: skip
        hint = f" Go to one first: {' or '.join(where)}." if where else ""
        raise Refused("There is no building site here." + hint)
    return found


async def check_contracts(ctx: RunContext[TurnRun]) -> str:
    """The village's building contracts: what is being built, where, and what it still needs."""
    overlap.renew()
    lines = []
    for c in contracts.active():
        need, have = c["need"], c["have"]
        if c["status"] == "site":
            choices = "; ".join(f"{i}: {s['name']}" for i, s in enumerate(c["sites"], start=1))
            lines.append(f"#{c['id']} {c['kind'].replace('_', ' ')}: the foreman must pick a "
                         f"site ({choices}).")  # fmt: skip
            continue
        where = f" ({c['chosen']['name']})" if c.get("chosen") else ""
        lines.append(
            f"#{c['id']} {c['kind'].replace('_', ' ')} at {site_names.name(c)}{where}: "
            f"{round(contracts.progress(c) * 100)}% built, work {have['hours']:g}/"
            f"{need['hours']} hours, material "
            f"{have['construction_material']}/{need['construction_material']}, parts "
            f"{have['parts']}/{need['parts']}, €{c['wage']} a day for builders and "
            f"€{c.get('foreman_wage') or kinds.foreman_wage(c['wage'])} for the foreman, "
            f"€{c['budget']} of its budget left. {site_names.step(c)}"
        )
    return "\n".join(lines) or "Nothing is being built. buildable_places lists what can be."


_HOW = (
    "To start one, put it to a vote at the Town Hall: submit_proposal with kind "
    "construction, place (as written above), villager (the foreman), amount (the "
    "builders' daily wage) and foreman_wage (the foreman's, usually more: they lead). The "
    "budget is the materials at the Market price and every work hour at those wages. The "
    "Treasury moves it to public works when it passes, and gets back what is not spent."
)


async def buildable_places(ctx: RunContext[TurnRun]) -> str:
    """What the village can really build now, what each costs, and what is already being
    built. Check this before you plan, promise or propose a building: anything not listed here
    cannot be built."""
    if not place_add.can_change():
        return "This island's map cannot change: nothing new can be built."
    under_way, room = {c["kind"] for c in contracts.active()}, kinds.room()
    wage, stored, lines = kinds.MIN_WAGE, contracts.stored(), []
    foreman = kinds.foreman_wage(wage)
    for b in kinds.buildable():
        cost = kinds.cost_of(b["key"])
        cost = cost.half() if b["rebuild"] else cost
        if b["key"] in under_way and b["key"] != kinds.HOME:
            continue
        what = f"rebuild {b['name']}" if b["rebuild"] else b["name"]
        budget = kinds.budget(cost, wage, foreman, stored)
        wait = "" if budget <= room else " It would dip into the Treasury's reserve."
        lines.append(f"- {what} (place \"{b['key'].replace('_', ' ')}\"): {cost.material} "
                     f"construction material, {cost.parts} parts, {cost.hours} work hours: "
                     f"a budget of €{budget} at the lowest wages.{wait}")  # fmt: skip
    busy = [f"#{c['id']} {c['kind'].replace('_', ' ')}" for c in contracts.active()]
    head = "Being built now: " + ", ".join(busy) + "." if busy else "Nothing is being built now."
    if not lines:
        return head + " Nothing else can be built: every place stands."
    held = (f"The Government Hall's store holds {stored['construction_material']} construction "
            f"material and {stored['parts']} parts: they go to the next site.\n"
            if any(stored.values()) else "")  # fmt: skip
    return (f"{head}\n{kinds.room_text()}\n{held}The village can build "
            f"(builders €{wage} a day, foreman €{foreman}):\n" + "\n".join(lines)
            + "\n" + _HOW)  # fmt: skip


async def choose_site(ctx: RunContext[TurnRun], contract_id: int, site: int) -> str:
    """As foreman: pick where the new place will stand (see check_contracts for the sites).

    Args:
        contract_id: The contract's number.
        site: The site's number (1 to 3).
    """
    run = ctx.deps
    found = contracts.choose_site(contract_id, site, run.slug, run.round)
    return f"The site is chosen. A building site now stands {found['chosen']['name']}."


async def deliver_materials(ctx: RunContext[TurnRun], item: str, count: int) -> str:
    """Give construction material or parts you carry to the building site here. The contract
    pays you the Market price for each.

    Args:
        item: construction material, or parts.
        count: How many.
    """
    run = ctx.deps
    contract = _here(run)
    kind = "parts" if "part" in item.lower() else "construction_material"
    held = [i for i in items.held(run.slug) if i["kind"] == kind][: max(0, count)]
    if not held:
        raise Refused(f"You carry no {kind.replace('_', ' ')}.")
    taken = payments.deliver(contract, run.slug, kind, len(held))
    if not taken and contract["have"][kind] >= contract["need"][kind]:
        raise Refused(f"The site has all the {kind.replace('_', ' ')} it needs. "
                      + site_names.step(contract))  # fmt: skip
    if not taken:
        raise Refused("The site's budget cannot pay for any more.")
    for item_row in held[:taken]:
        items.move(item_row["id"], None, "gone")
    events.record(run, "delivered", f"{_first(run.slug)} delivered {taken} "
                  f"{kind.replace('_', ' ')} to the building site.")  # fmt: skip
    return f"You hand over {taken} and are paid €{taken * kinds.PRICES[kind]}."


async def build_here(ctx: RunContext[TurnRun]) -> str:
    """Work an hour on the building site here, for the contract's wage."""
    run = ctx.deps
    contract = _here(run)
    me = bodies.get(run.slug)
    if me is None or me.energy < 15:
        raise Refused("You are too tired to build.")
    line = payments.work_hour(contract, run.slug, run.round)
    bodies.add_stats(run.slug, energy=-4)
    events.record(run, "worked", f"{_first(run.slug)} worked on the building site.",
                  data={"site": contract["id"]})  # fmt: skip
    return line


def flags(run: TurnRun) -> set[str]:
    found = contracts.active()
    if not found:
        return set()
    flags_ = {"contract_open"}
    if any(c["status"] == "site" and c["foreman"] in (None, run.slug) for c in found):
        flags_.add("picks_site")
    return flags_


def todo(slug: str) -> list[str]:
    """The foreman's next step, and a line for everyone while a site needs hands."""
    lines = []
    for c in contracts.active():
        what = c["kind"].replace("_", " ")
        if c["status"] == "site" and c["foreman"] == slug:
            lines.append(f"You are foreman of the new {what}: pick its site (check_contracts, "
                         "then choose_site).")  # fmt: skip
        elif c["status"] == "building":
            boss = " You are its foreman: your hours count one and a half." if (
                c["foreman"] == slug) else ""  # fmt: skip
            lines.append(
                f"The {what} is being built ({round(contracts.progress(c) * 100)}%, "
                f"€{c['wage']} a day for builders). {site_names.step(c)}{boss}"
            )
    return lines[:2]


TOOLS = (
    ToolDef(buildable_places, minutes=2),
    ToolDef(check_contracts, tier="situational", needs=frozenset({"contract_open"}), minutes=2),
    ToolDef(choose_site, tier="situational", needs=frozenset({"picks_site"}), minutes=5),
    ToolDef(deliver_materials, tier="situational", needs=frozenset({"contract_open"}), minutes=5),
    ToolDef(build_here, tier="situational", needs=frozenset({"contract_open"}), minutes=45),
)
