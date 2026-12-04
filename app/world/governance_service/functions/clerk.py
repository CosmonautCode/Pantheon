"""The Clerk (doc 05 section 7): counts votes each hour, enacts and announces results."""

from __future__ import annotations

from app.foundation.common_service import village_time
from app.foundation.database_service.repositories import events, town, world_state
from app.world.governance_service.functions import laws, votes

__all__ = ["announce", "open_votes", "settle"]


def settle(round_no: int) -> list[int]:
    """Close every proposal that is decided. Returns their ids."""
    closed = []
    for proposal in town.proposals("open"):
        result = votes.outcome(proposal, round_no)
        if result is None or not town.set_proposal_status(proposal["id"], result):
            continue
        tally = town.votes_on(proposal["id"])
        yes = sum(1 for c in tally.values() if c == "yes")
        note = laws.enact(proposal, round_no) if result == "passed" else "Nothing changes."
        events.append(
            round_no,
            f"proposal_{result}",
            actor="clerk",
            place="town_hall",
            text=f'The Clerk announces: proposal #{proposal["id"]} "{proposal["text"]}" '
            f"{result} with {yes} yes of {votes.needed()} needed. {note}",
            data={"reach": "village", "proposal": proposal["id"], "public_record": True},
        )
        closed.append(proposal["id"])
    return closed


def open_votes(slug: str) -> list[str]:
    """To-do lines for open proposals this villager has not voted on."""
    lines = []
    for p in town.proposals("open"):
        if slug not in town.votes_on(p["id"]):
            when = village_time.label(p["closes_round"])
            lines.append(
                f'Vote open: #{p["id"]} "{p["text"]}" (closes {when}). '
                "Vote yes or no at the Town Hall."
            )
    return lines


def announce(round_no: int) -> None:
    """08:00: the Clerk reminds everyone of open votes; on day 1, opens the mayor election."""
    if village_time.hour_of(round_no) != 8:
        return
    open_now = town.proposals("open")
    if open_now:
        names = "; ".join(f'#{p["id"]} "{p["text"]}"' for p in open_now[:4])
        events.append(
            round_no,
            "clerk_notice",
            actor="clerk",
            place="town_hall",
            text=f"The Clerk reminds everyone: votes are open at the Town Hall: {names}.",
            data={"reach": "village"},
        )
    if not town.holder("mayor") and not world_state.get("mayor_called"):
        world_state.set_value("mayor_called", round_no)
        events.append(
            round_no,
            "clerk_notice",
            actor="clerk",
            place="town_hall",
            text="The Clerk announces: Halden has no mayor. Anyone may stand: go to the Town "
            "Hall and submit an office proposal naming yourself as mayor. 70% of the village "
            "must vote yes.",
            data={"reach": "village"},
        )
