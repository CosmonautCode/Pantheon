"""The Clerk (doc 05 section 7): counts votes each hour, enacts and announces results."""

from __future__ import annotations

from app.foundation.database_service.repositories import events, town
from app.world.governance_service.functions import laws, votes

__all__ = ["settle"]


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
            round_no, f"proposal_{result}", actor="clerk", place="town_hall",
            text=f"The Clerk announces: proposal #{proposal['id']} \"{proposal['text']}\" "
            f"{result} with {yes} yes of {votes.needed()} needed. {note}",
            data={"reach": "village", "proposal": proposal["id"], "public_record": True},
        )  # fmt: skip
        closed.append(proposal["id"])
    return closed
