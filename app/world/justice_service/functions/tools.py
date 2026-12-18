"""Watch House tools: file a complaint, give a statement, read rulings; the Constable's arrest."""

from __future__ import annotations

from pydantic_ai import RunContext

from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import bodies, events, justice, town
from app.world.justice_service.functions import record
from app.world.map_service import get_map_manager

__all__ = ["TOOLS", "appeal", "detain", "file_complaint", "give_statement", "read_rulings"]

_WATCH = frozenset({"watch_house"})


def _me(run: TurnRun) -> str:
    return agents.name_of(run.slug).split()[0]


async def file_complaint(ctx: RunContext[TurnRun], villager: str, what: str) -> str:
    """Complain at the Watch House about a villager who wronged you. The watch must then find
    and arrest them; the Warden checks the record and rules.

    Args:
        villager: Who you accuse.
        what: What they did.
    """
    run = ctx.deps
    slug = agents.slug_for(villager)
    if slug is None or slug == run.slug:
        raise Refused(f"You cannot accuse {villager}.")
    claim = {"filer": run.slug, "accused": slug, "what": what.strip(), "round": run.round}
    if record.already_ruled(claim):
        raise Refused("The Warden already ruled on that. A crime is tried once (read_rulings).")
    cid = justice.add_complaint(run.slug, slug, what.strip()[:300], run.round)
    justice.set_status(cid, "reported")  # doc 35: waits for an arrest
    events.record(
        run, "complaint_filed", f"{_me(run)} filed complaint #{cid} against "
        f"{agents.name_of(slug)}: {what.strip()}", target=slug, data={"complaint": cid},
    )  # fmt: skip
    return (f"Complaint #{cid} is filed. The constable or the watchman must now find and "
            f"arrest {agents.name_of(slug).split()[0]}; then the Warden rules.")


async def give_statement(ctx: RunContext[TurnRun], complaint_id: int, text: str) -> str:
    """Give the Warden your account of a complaint.

    Args:
        complaint_id: The complaint's number.
        text: What you saw or know.
    """
    run = ctx.deps
    if not any(c["id"] == complaint_id for c in justice.complaints("open")):
        raise Refused(f"There is no open complaint #{complaint_id}.")
    justice.add_statement(complaint_id, run.slug, text.strip()[:400], run.round)
    return "The Warden has your statement."


async def read_rulings(ctx: RunContext[TurnRun]) -> str:
    """Read the Warden's latest rulings."""
    found = [c for c in justice.complaints(limit=10) if c["ruling"]]
    return "\n".join(f"#{c['id']}: {c['ruling']}" for c in found) or "No rulings yet."


async def detain(ctx: RunContext[TurnRun], villager: str, reason: str) -> str:
    """As Constable: hold a villager here at the Watch House for 2 hours.

    Args:
        villager: Who you detain.
        reason: Why.
    """
    run = ctx.deps
    slug = agents.slug_for(villager)
    body = bodies.get(slug) if slug else None
    if body is None or body.place != run.place or body.status != "awake":
        raise Refused(f"{villager} is not here.")
    bodies.update(slug, status="detained", status_until=run.round + 2,
                  place=get_map_manager().or_fallback("watch_house"))  # fmt: skip
    events.record(
        run, "detained", f"Constable {_me(run)} detained {body.first_name}: {reason}",
        target=slug, data={"public_record": True},
    )  # fmt: skip
    return f"{body.first_name} is held at the Watch House for 2 hours."


async def appeal(ctx: RunContext[TurnRun], complaint_id: int, why: str) -> str:
    """Appeal a ruling against you: the village votes on it at the Government Hall.

    Args:
        complaint_id: The complaint that was ruled against you.
        why: Why the ruling was wrong.
    """
    run = ctx.deps
    found = justice.get(complaint_id)
    if not found or found["accused"] != run.slug or found["status"] != "upheld":
        raise Refused(f"There is no upheld ruling #{complaint_id} against you to appeal.")
    if any(p["kind"] == "appeal" and p["details"].get("complaint") == complaint_id
           for p in town.proposals(limit=200)):  # fmt: skip
        raise Refused("That ruling was already appealed.")
    text = f"Overturn the ruling on complaint #{complaint_id}: {why.strip()}"
    pid = town.add_proposal(run.slug, "appeal", text, {"complaint": complaint_id}, run.round,
                            run.round + 12)  # fmt: skip
    town.cast_vote(pid, run.slug, "yes")
    events.record(run, "proposal_submitted", f'{_me(run)} appealed: "{text}" (proposal #{pid})',
                  data={"reach": "village", "proposal": pid})  # fmt: skip
    return f"Your appeal is proposal #{pid}. The village has 12 hours to vote."


TOOLS = (
    ToolDef(file_complaint, tier="place", places=_WATCH, minutes=10),
    ToolDef(give_statement, tier="place", places=_WATCH, minutes=5),
    ToolDef(read_rulings, tier="place", places=_WATCH, minutes=2),
    ToolDef(appeal, tier="place", places=frozenset({"town_hall"}), minutes=10),
    ToolDef(detain, tier="situational", needs=frozenset({"office:constable"}), minutes=10),
)
