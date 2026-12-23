"""Proposals and votes (doc 05 section 7). The rules are adjustable (``vote_rules``): by
default a vote is open 24 hours and passes when more than half of the votes cast are yes.
There is no minimum turnout: one yes and nothing else passes. It is settled early only when
the votes still out could not change the result. The proposer counts as a yes.
"""

from __future__ import annotations

from app.foundation.database_service.repositories import bodies, town
from app.world.governance_service.functions import vote_rules

__all__ = [
    "ALL_KINDS",
    "KINDS",
    "OFFICES",
    "OFFICE_NAMES",
    "OPEN_ROUNDS",
    "PASS_SHARE",
    "SEATS",
    "needed",
    "outcome",
    "submit",
]

KINDS = (
    "law",
    "fund",
    "office",
    "close_place",
    "ban",
    "recipe",
    "recall",
    "suspend_elections",
    "restore_elections",
    "curfew",
    "punishment",
    "votes_suspended",
    "basic_income",
    "state_jobs",
    "price_cap",
    "wealth_tax",
    "repeal",
    "construction",  # doc 35: build a place (place: its kind; villager: the foreman)
    "cancel_construction",  # stop a building project (amount: its number); the budget returns
    "evacuate",  # doc 35: leave the island for good (in a democracy, by vote)
)  # at the Hall (doc 34: any law kind)
ALL_KINDS = (*KINDS, "appeal")
OFFICES = ("mayor", "treasurer", "constable", "councillor")  # "mayor": the governor's key
OFFICE_NAMES = {"mayor": "governor"}  # what villagers and pages call an office
# A seat is its own proposal kind ("governor", "councillor" ...), stored as an office proposal.
SEATS = {"governor": "mayor", "treasurer": "treasurer", "constable": "constable",
         "councillor": "councillor"}  # fmt: skip
OPEN_ROUNDS, PASS_SHARE = 24, 0.5  # the defaults; vote_rules holds the live values


def _living() -> list[str]:
    return [b.slug for b in bodies.living()]


def needed() -> float:
    """The share of the votes cast that must be yes (strictly more than this)."""
    return float(vote_rules.get()["pass_share"])


def _passes(yes: int, no: int) -> bool:
    return yes > 0 and yes > (yes + no) * needed()


def submit(author: str, kind: str, text: str, details: dict, round_no: int) -> int:
    hours = int(vote_rules.get()["open_hours"])
    proposal_id = town.add_proposal(author, kind, text, details, round_no, round_no + hours)
    town.cast_vote(proposal_id, author, "yes")
    return proposal_id


def outcome(proposal: dict, round_no: int) -> str | None:
    """``passed``, ``rejected`` or ``None`` (still open). Abstentions do not count."""
    living = set(_living())
    votes = {v: c for v, c in town.votes_on(proposal["id"]).items() if v in living}
    yes = sum(1 for c in votes.values() if c == "yes")
    no = sum(1 for c in votes.values() if c == "no")
    out = len(living) - len(votes)
    if round_no >= proposal["closes_round"]:
        return "passed" if _passes(yes, no) else "rejected"
    if vote_rules.get()["mandatory"]:  # compulsory voting: everyone gets their say first
        if out:
            return None
        return "passed" if _passes(yes, no) else "rejected"
    if _passes(yes, no + out):  # even if everyone left votes no
        return "passed"
    if not _passes(yes + out, no):  # even if everyone left votes yes
        return "rejected"
    return None
