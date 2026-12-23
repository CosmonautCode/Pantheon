"""Requests to the ruler (the user's report of 2026-12-23). Where votes are suspended, a villager
can still put a proposal to the governor. It goes on the board as a request, and the governor
grants it (it is enacted as if it had passed), refuses it, or lets it lapse after three days.

A request is a proposal with the status ``request``; the Clerk's vote count never touches it.
"""

from __future__ import annotations

from pydantic_ai import RunContext

from app.foundation.common_service import agents, village_time
from app.foundation.common_service.models.tools import Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import events, town
from app.world.governance_service.functions import laws, regime

__all__ = ["LAPSE_HOURS", "STATUS", "TOOLS", "file", "flags", "grant_request", "lapse",
           "only_requests",
           "refuse_request", "todo", "waiting"]  # fmt: skip

STATUS, LAPSE_HOURS, SHOWN = "request", 72, 4


def only_requests() -> bool:
    """No votes now: proposals go to the governor instead."""
    return laws.votes_suspended() or regime.get() == "dictatorship"


def waiting() -> list[dict]:
    return sorted(town.proposals(STATUS), key=lambda p: p["id"])


def file(run: TurnRun, kind: str, text: str, details: dict) -> str:
    """Put a proposal to the governor. Returns what the villager is told."""
    ruler = town.holder("mayor")
    if not ruler:
        raise Refused("Votes are suspended and there is no governor to ask.")
    pid = town.add_proposal(run.slug, kind, text, details, run.round, run.round + LAPSE_HOURS)
    town.set_status(pid, STATUS)
    who = agents.name_of(ruler)
    events.record(run, "request_filed", f'{agents.name_of(run.slug).split()[0]} asked Governor '
                  f'{who} to grant #{pid}: "{text}"', target=ruler,
                  data={"reach": "village", "proposal": pid})  # fmt: skip
    return f"There is no vote now. Request #{pid} is on the board for {who} to grant or refuse."


def _mine(run: TurnRun, number: int) -> dict:
    if town.holder("mayor") != run.slug:
        raise Refused("Only the governor answers requests.")
    found = town.get_proposal(number)
    if not found or found["status"] != STATUS:
        listed = ", ".join(f"#{p['id']}" for p in waiting()) or "none"
        raise Refused(f"There is no request #{number}. Waiting: {listed}.")
    return found


async def grant_request(ctx: RunContext[TurnRun], number: int) -> str:
    """As governor: grant a request on the board. It takes effect as if the village had voted it.

    Args:
        number: The request's number.
    """
    run = ctx.deps
    found = _mine(run, number)
    town.set_status(found["id"], "passed")
    note = laws.enact(found, run.round)
    events.record(run, "request_granted", f"Governor {agents.name_of(run.slug)} granted request "
                  f'#{found["id"]}: "{found["text"]}". {note}',
                  data=_record(found))
    return f"Granted. {note}"


async def refuse_request(ctx: RunContext[TurnRun], number: int, reason: str = "") -> str:
    """As governor: refuse a request on the board.

    Args:
        number: The request's number.
        reason: Why, in a sentence (optional).
    """
    run = ctx.deps
    found = _mine(run, number)
    town.set_status(found["id"], "rejected")
    why = f" {reason.strip()}" if reason.strip() else ""
    events.record(run, "request_refused", f"Governor {agents.name_of(run.slug)} refused request "
                  f'#{found["id"]}: "{found["text"]}".{why}',
                  data=_record(found))
    return "Refused."


def _record(found: dict) -> dict:
    return {"reach": "village", "proposal": found["id"], "public_record": True}


def lapse(round_no: int) -> None:
    """A request nobody answered in three days is dropped."""
    for found in waiting():
        if round_no >= found["closes_round"]:
            town.set_status(found["id"], "lapsed")
            events.append(round_no, "request_lapsed", actor="clerk", place="town_hall",
                          text=f'The Clerk notes: request #{found["id"]} "{found["text"]}" got '
                          "no answer from the governor and is dropped.",
                          data={"reach": "village", "proposal": found["id"]})  # fmt: skip


def todo(slug: str) -> list[str]:
    found = waiting()
    if not found or town.holder("mayor") != slug:
        return []
    listed = "; ".join(f'#{p["id"]} from {agents.name_of(p["author"]).split()[0]}: "{p["text"]}" '
                       f"(until {village_time.label(p['closes_round'])})"
                       for p in found[:SHOWN])  # fmt: skip
    more = f" And {len(found) - SHOWN} more." if len(found) > SHOWN else ""
    return [f"REQUESTS TO YOU: {listed}.{more} grant_request or refuse_request."]


def flags(run: TurnRun) -> set[str]:
    return {"requests_waiting"} if waiting() and town.holder("mayor") == run.slug else set()


TOOLS = (
    ToolDef(grant_request, tier="situational", needs=frozenset({"requests_waiting"}), minutes=10),
    ToolDef(refuse_request, tier="situational", needs=frozenset({"requests_waiting"}), minutes=5),
)
