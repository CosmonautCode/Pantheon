"""Offers, gifts by offer, requests, and answers to them (doc 05 section 3)."""

from __future__ import annotations

from pydantic_ai import RunContext

from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import ANY_TURN, Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import events, offers
from app.sim.a2a_service.functions import common, feelings, goods, sharing
from app.world.item_service import get_item_manager
from app.world.village_service import get_village_manager

__all__ = ["OPEN_LIMIT", "TOOLS", "accept", "decline", "expire", "offer", "request", "see_offers"]

OPEN_LIMIT, LIFETIME = 3, 6


def _first(slug: str) -> str:
    return agents.name_of(slug).split()[0]


def _buy_it_instead(wanted: dict[str, int]) -> None:
    """Cash offered to anyone for goods the stall sells would only be held for hours."""
    stock = get_village_manager().market_stock()
    if wanted and all(stock.get(kind, 0) > 0 for kind in wanted):
        names = ", ".join(wanted)
        raise Refused(f"The Market stall here sells {names} now: use buy_item and you have it at "
                      "once. An offer would only hold your money.")  # fmt: skip


async def offer(ctx: RunContext[TurnRun], villager: str, give: str, want: str = "nothing") -> str:
    """Offer a trade (or a gift, wanting nothing). What you give is held until they answer.

    Args:
        villager: Who you offer it to, or "market" for a public offer at the Market board.
        give: What you give, e.g. "2 apples, €3".
        want: What you want back, e.g. "1 fish", or "nothing" for a gift.
    """
    run = ctx.deps
    public = villager.strip().lower() in ("market", "anyone", "everyone")
    if public and run.place != "market":
        raise Refused("Public offers are posted at the Market.")
    body = None if public else await common.reach(run, villager)
    if len(offers.open_from(run.slug)) >= OPEN_LIMIT:
        raise Refused("You already have 3 open offers. Wait for answers first.")
    given, wanted = goods.parse(give), goods.parse(want)
    if not given:
        raise Refused("Offer something.")
    if public and set(given) == {"credits"}:
        _buy_it_instead(wanted)
    goods.hold(run.slug, given)
    to_slug = body.slug if body else None
    offer_id = offers.create(
        run.slug, to_slug, given, wanted, None, run.round, run.round + LIFETIME
    )
    who = body.first_name if body else "anyone at the Market"
    text = f"{_first(run.slug)} offered {who} {goods.describe(given)}" + (
        f" for {goods.describe(wanted)}." if wanted else " as a gift."
    )
    events.record(run, "offered", text, target=to_slug, data={"offer": offer_id})
    return f"Offer #{offer_id} is made. Your side is held until it is answered or expires."


async def request(ctx: RunContext[TurnRun], villager: str, want: str, reason: str) -> str:
    """Ask a villager here for something. They may answer with an offer.

    Args:
        villager: Who you ask.
        want: What you would like, e.g. "2 bread".
        reason: Why you need it.
    """
    run = ctx.deps
    body = await common.reach(run, villager)
    common.aim(run, body)
    wanted = goods.parse(want)
    text = f'{_first(run.slug)} asked {body.first_name} for {goods.describe(wanted)}: "{reason}"'
    events.record(run, "requested", text, target=body.slug, data={"want": wanted})
    return f"You asked {body.first_name}." + get_item_manager().stall_hint(run.slug, want)


def _mine(run: TurnRun, offer_id: int) -> dict:
    found = offers.get(offer_id)
    if not found or found["status"] != "open":
        raise Refused(f"There is no open offer #{offer_id}.")
    if found["to_slug"] not in (run.slug, None) or found["from_slug"] == run.slug:
        raise Refused(f"Offer #{offer_id} is not made to you.")
    return found


async def accept(ctx: RunContext[TurnRun], offer_id: int) -> str:
    """Accept an offer made to you (you must have what it asks for).

    Args:
        offer_id: The offer's number.
    """
    run = ctx.deps
    found = _mine(run, offer_id)
    giver = found["from_slug"]
    if found["to_slug"] is None and run.place != "market":
        raise Refused("Market offers are taken at the Market.")
    goods.hand_over(run.slug, giver, found["want"])
    if not offers.set_status(offer_id, "accepted"):
        goods.hand_over(giver, run.slug, found["want"])
        raise Refused("Too late: that offer is closed.")
    goods.deliver(giver, run.slug, found["give"])
    deed = "fair_trade" if found["want"] else "gift"
    data = {"offer": offer_id, **({"deed": "fair_trade"} if found["want"] else {})}
    events.record(
        run,
        "accepted",
        f"{_first(run.slug)} accepted {_first(giver)}'s offer.",
        target=giver,
        data=data,
    )
    feelings.deed(run.slug, giver, deed, run.round, "offer accepted")
    shared = sharing.on_accept(found, run.slug, run.round)
    return f"Done. You received {goods.describe(found['give'])}.{shared}"


async def decline(ctx: RunContext[TurnRun], offer_id: int) -> str:
    """Turn down an offer made to you.

    Args:
        offer_id: The offer's number.
    """
    run = ctx.deps
    found = _mine(run, offer_id)
    if found["to_slug"] is None:
        raise Refused("Market offers need no answer; just leave them.")
    if offers.set_status(offer_id, "declined"):
        goods.release(found["from_slug"], found["give"])
    events.record(
        run,
        "declined",
        f"{_first(run.slug)} declined {_first(found['from_slug'])}'s offer.",
        target=found["from_slug"],
        data={"offer": offer_id},
    )
    return "You declined."


async def see_offers(ctx: RunContext[TurnRun]) -> str:
    """List the offers waiting for you (and the Market board, if you are there)."""
    run = ctx.deps
    found = [o for o in offers.open_for(run.slug) if o["to_slug"] or run.place == "market"]
    if not found:
        return "No offers are waiting for you."
    return "\n".join(
        f"#{o['id']} from {_first(o['from_slug'])}: gives {goods.describe(o['give'])}, wants "
        f"{goods.describe(o['want'])}"
        for o in found
    )


def expire(round_no: int) -> int:
    """Close offers past their time and give the escrow back. Returns how many."""
    closed = 0
    for found in offers.expired(round_no):
        if offers.set_status(found["id"], "expired"):
            goods.release(found["from_slug"], found["give"])
            closed += 1
    return closed


_ANSWER = frozenset({"offer_waiting"})
TOOLS = (
    ToolDef(offer, minutes=2, kinds=ANY_TURN),
    ToolDef(request, minutes=2, kinds=ANY_TURN),
    ToolDef(accept, tier="situational", needs=_ANSWER, minutes=2, kinds=ANY_TURN),
    ToolDef(decline, tier="situational", needs=_ANSWER, minutes=1, kinds=ANY_TURN),
    ToolDef(see_offers, tier="situational", needs=_ANSWER, minutes=0, kinds=ANY_TURN),
)
