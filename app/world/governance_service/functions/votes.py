"""Proposals and votes (doc 05 section 7). The rules are adjustable (``vote_rules``): by
default a vote is open 24 hours and passes when more than half of the living vote yes. It
fails early when that can no longer be reached. The proposer counts as a yes.
"""

from __future__ import annotations

import math

from app.foundation.database_service.repositories import bodies, town
from app.world.governance_service.functions import vote_rules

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
OPEN_ROUNDS, PASS_SHARE = 24, 0.5  # the defaults; vote_rules holds the live values


def _living() -> list[str]:
    return [b.slug for b in bodies.all_bodies() if b.status != "faded"]


def needed() -> int:
    """Yes votes needed: strictly more than the share (half of 15 is 7.5, so 8)."""
    return math.floor(len(_living()) * vote_rules.get()["pass_share"]) + 1


def submit(author: str, kind: str, text: str, details: dict, round_no: int) -> int:
    hours = int(vote_rules.get()["open_hours"])
    proposal_id = town.add_proposal(author, kind, text, details, round_no, round_no + hours)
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
