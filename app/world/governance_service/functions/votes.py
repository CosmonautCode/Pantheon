"""Proposals and votes (doc 05 section 7): open 12 hours, pass at 70% of the living, fail
early when 70% can no longer be reached. The proposer counts as a yes.
"""

from __future__ import annotations

import math

from app.foundation.database_service.repositories import bodies, town

__all__ = [
    "ALL_KINDS",
    "KINDS",
    "OFFICES",
    "OPEN_ROUNDS",
    "PASS_SHARE",
    "needed",
    "outcome",
    "submit",
]

KINDS = ("law", "fund", "office", "restore", "close_place", "ban", "recipe")  # at the Hall
ALL_KINDS = (*KINDS, "appeal")
OFFICES = ("mayor", "treasurer", "constable")
OPEN_ROUNDS, PASS_SHARE = 12, 0.7


def _living() -> list[str]:
    return [b.slug for b in bodies.all_bodies() if b.status != "faded"]


def needed() -> int:
    return math.ceil(len(_living()) * PASS_SHARE)


def submit(author: str, kind: str, text: str, details: dict, round_no: int) -> int:
    proposal_id = town.add_proposal(author, kind, text, details, round_no, round_no + OPEN_ROUNDS)
    town.cast_vote(proposal_id, author, "yes")
    return proposal_id


def outcome(proposal: dict, round_no: int) -> str | None:
    """``passed``, ``rejected`` or ``None`` (still open)."""
    living = set(_living())
    votes = {v: c for v, c in town.votes_on(proposal["id"]).items() if v in living}
    yes = sum(1 for c in votes.values() if c == "yes")
    still_out = len(living) - len(votes)
    need = needed()
    if yes >= need:
        return "passed"
    if yes + still_out < need or round_no >= proposal["closes_round"]:
        return "rejected"
    return None
