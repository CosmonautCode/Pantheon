"""A council of up to two (plan 14 E12). The governor appoints, dismisses or dissolves it. With a
council, bigger spending (€21 to €100), a tax of 11 to 20% and the weekly budget need one
councillor's yes; when every councillor says no, the item fails."""

from __future__ import annotations

import json

from pydantic_ai import RunContext

from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import events, town, world_state
from app.world.economy_service import get_economy_manager
from app.world.governance_service.functions import budget, nation

__all__ = [
    "MAX_COUNCIL", "TOOLS", "appoint_councillor", "council_vote", "dismiss_councillor",
    "dissolve_council", "members", "pending", "propose_to_council", "record", "seat", "todo",
]  # fmt: skip

MAX_COUNCIL, MAX_SPEND, MAX_TAX = 2, 100, 20
_MAYOR, _COUNCIL = frozenset({"office:mayor"}), frozenset({"councillor"})


def members() -> list[str]:
    return json.loads(world_state.get("council") or "[]")


def _set_members(found: list[str]) -> None:
    world_state.set_value("council", json.dumps(found))


def seat(slugs: list[str]) -> None:
    """The council a world starts with (founding.py); the governor changes it after that."""
    _set_members(slugs[:MAX_COUNCIL])


def pending() -> list[dict]:
    return [i for i in json.loads(world_state.get("council_items") or "[]")
            if i["status"] == "open"]  # fmt: skip


def record(limit: int = 12) -> list[dict]:
    """Every council item, newest first, with each councillor's vote (council votes are
    announced in public)."""
    return list(reversed(json.loads(world_state.get("council_items") or "[]")))[:limit]


def _save_items(found: list[dict]) -> None:
    world_state.set_value("council_items", json.dumps(found))


def _announce(run: TurnRun, kind: str, text: str) -> None:
    events.record(run, kind, text, data={"reach": "village", "public_record": True})


async def appoint_councillor(ctx: RunContext[TurnRun], villager: str) -> str:
    """As governor: appoint a councillor (at most two, paid by the Treasury, no other seat).

    Args:
        villager: Who.
    """
    run, found = ctx.deps, members()
    slug = agents.slug_for(villager)
    if slug is None or slug == run.slug or slug in found:
        raise Refused(f"{villager} cannot be appointed.")
    office = next((o for o, h in town.offices().items() if h == slug), None)
    if office:  # one villager, one seat (seats.py)
        raise Refused(f"{agents.name_of(slug)} already holds a seat ({office}). One villager "
                      "holds one seat.")  # fmt: skip
    if len(found) >= MAX_COUNCIL:
        raise Refused("The council is full. Dismiss someone first.")
    _set_members([*found, slug])
    _announce(run, "council_appointed", f"Governor {agents.name_of(run.slug)} appointed "
              f"{agents.name_of(slug)} to the council.")  # fmt: skip
    return f"{agents.name_of(slug)} sits on the council."


async def dismiss_councillor(ctx: RunContext[TurnRun], villager: str) -> str:
    """As governor: remove a councillor.

    Args:
        villager: Who.
    """
    slug = agents.slug_for(villager)
    if slug not in members():
        raise Refused(f"{villager} is not on the council.")
    _set_members([m for m in members() if m != slug])
    _announce(
        ctx.deps, "council_dismissed", f"{agents.name_of(slug)} was dismissed from the council."
    )
    return "Dismissed."


async def dissolve_council(ctx: RunContext[TurnRun]) -> str:
    """As governor: dissolve the council. You decide alone again, within the solo limits."""
    _set_members([])
    _save_items([])
    _announce(ctx.deps, "council_dissolved", f"Governor {agents.name_of(ctx.deps.slug)} dissolved "
              "the council.")  # fmt: skip
    return "The council is dissolved."


async def propose_to_council(
    ctx: RunContext[TurnRun], action: str, amount: int, reason: str,
    villager: str | None = None, repairs: int | None = None,
) -> str:  # fmt: skip
    """As governor, with a council: ask it to approve spending, a tax, or the weekly budget.

    Args:
        action: spend (pay a villager €21 to €100), tax (11 to 20%), or budget (this week's caps).
        amount: For spend: euros. For tax: percent. For budget: the cap for aid, in euros.
        reason: Why, in a sentence.
        villager: For spend: who is paid.
        repairs: For budget: the cap for repairs (public jobs), in euros.
    """
    run = ctx.deps
    if not members():
        raise Refused("There is no council. Appoint councillors first, or act alone.")
    details = {"amount": int(amount), "reason": reason.strip()}
    if action == "spend":
        details["villager"] = agents.slug_for(villager or "")
        if not details["villager"] or not 1 <= amount <= MAX_SPEND:
            raise Refused(f"Name who is paid, €1 to €{MAX_SPEND}.")
    elif action == "tax" and not 0 <= amount <= MAX_TAX:
        raise Refused(f"A tax of 0 to {MAX_TAX}%.")
    elif action == "budget":
        details["repairs"] = int(repairs or 0)
    elif action not in ("spend", "tax"):
        raise Refused("Actions are spend, tax or budget.")
    found = json.loads(world_state.get("council_items") or "[]")
    item = {"id": len(found) + 1, "action": action, "details": details, "votes": {},
            "round": run.round, "status": "open"}  # fmt: skip
    _save_items([*found, item])
    _announce(run, "council_item", f"Governor {agents.name_of(run.slug)} asks the council: "
              f"{action} {amount} ({reason.strip()}).")  # fmt: skip
    return f"Council item #{item['id']} waits for a councillor's vote."


def _carry_out(item: dict, round_no: int) -> str:
    d, economy = item["details"], get_economy_manager()
    if item["action"] == "spend":
        economy.treasury_add(-d["amount"])
        economy.earn(d["villager"], d["amount"])
        return f"The Treasury pays {agents.name_of(d['villager'])} €{d['amount']}."
    if item["action"] == "tax":
        nation.set_value("tax_rate", d["amount"])
        return f"The wage tax is now {d['amount']}%."
    budget.set_budget(d["amount"], d.get("repairs", 0), round_no)
    return f"This week's budget: aid €{d['amount']}, repairs €{d.get('repairs', 0)}."


async def council_vote(ctx: RunContext[TurnRun], item_id: int, choice: str) -> str:
    """As a councillor: vote yes or no on what the governor asks.

    Args:
        item_id: The council item's number.
        choice: yes or no.
    """
    run = ctx.deps
    found = json.loads(world_state.get("council_items") or "[]")
    item = next((i for i in found if i["id"] == item_id and i["status"] == "open"), None)
    if item is None or choice not in ("yes", "no"):
        raise Refused(f"There is no open council item #{item_id}; vote yes or no.")
    item["votes"][run.slug] = choice
    if choice == "yes":
        item["status"] = "passed"
        note = _carry_out(item, run.round)
    elif all(item["votes"].get(m) == "no" for m in members()):
        item["status"] = "failed"
        note = "It fails."
    else:
        note = "Waiting for the other councillor."
    _save_items(found)
    _announce(run, "council_vote", f"Councillor {agents.name_of(run.slug)} voted {choice} on "
              f"item #{item_id}. {note}")  # fmt: skip
    return note


def todo(slug: str) -> list[str]:
    if slug not in members():
        return []
    return [f"Council item #{i['id']}: the governor asks to {i['action']} {i['details']['amount']} "
            f"({i['details']['reason']}). Vote with council_vote." for i in pending()
            if slug not in i["votes"]]  # fmt: skip


TOOLS = (
    ToolDef(appoint_councillor, tier="situational", needs=_MAYOR, minutes=5),
    ToolDef(dismiss_councillor, tier="situational", needs=_MAYOR, minutes=5),
    ToolDef(dissolve_council, tier="situational", needs=_MAYOR, minutes=5),
    ToolDef(propose_to_council, tier="situational", needs=_MAYOR, minutes=5),
    ToolDef(council_vote, tier="situational", needs=_COUNCIL, minutes=2),
)
