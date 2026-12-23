"""Elections for Governor (plan 14 E16). Under democracy the governor serves a term; when it
ends, or when a recall passes or a petition forces it, an election opens at the Government Hall
for a day. Anyone may stand; the candidate with the most votes wins; a tie keeps the sitting
governor. While the seat is empty under democracy, an election opens at 08:00 each day. While
an election is open, the Clerk calls everyone to vote at ``REMIND_HOURS``, naming the candidates
and the turnout."""

from __future__ import annotations

import json
from collections import Counter

from pydantic_ai import RunContext

from app.foundation.common_service import agents, village_time
from app.foundation.common_service.models.tools import Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import bodies, events, town, world_state
from app.mind.relationship_service import get_relationship_manager
from app.world.governance_service.functions import promises as election_promises
from app.world.governance_service.functions import seats, vote_rules

__all__ = [
    "EMPTY_SEAT_HOUR", "REMIND_HOURS", "TOOLS", "current", "on_round", "open_election",
    "remind", "save", "stand_for_governor", "term_end", "todo", "vote_for_governor",
]  # fmt: skip

_HALL = frozenset({"town_hall"})
EMPTY_SEAT_HOUR = 8  # the founding notice promises an election at this hour
REMIND_HOURS = (12, 16, 20)  # the Clerk's calls to vote while an election is open


def current() -> dict | None:
    found = json.loads(world_state.get("election") or "null")
    return found if found and found.get("status") == "open" else None


def save(found: dict | None) -> None:
    world_state.set_value("election", json.dumps(found))


def term_end() -> int | None:
    start = world_state.get("term_start")
    if start is None or not town.holder("mayor"):
        return None
    return int(start) + 24 * int(vote_rules.get()["term_days"])


def open_election(round_no: int, why: str) -> None:
    if current():
        return
    hours = int(vote_rules.get()["open_hours"])
    save({"status": "open", "opened": round_no, "closes": round_no + hours,
           "candidates": [], "votes": {}, "why": why})  # fmt: skip
    events.append(round_no, "election_opened", actor="clerk", place="town_hall",
                  text=f"The Clerk opens an election for governor ({why}). Anyone may stand at the "
                  f"Government Hall; voting closes {village_time.label(round_no + hours)}.",
                  data={"reach": "village", "public_record": True})  # fmt: skip


async def stand_for_governor(ctx: RunContext[TurnRun], pitch: str, promises: str = "") -> str:
    """Stand as a candidate in the open election for governor.

    Args:
        pitch: One sentence: why you, and what you will do.
        promises: Up to three the village will check, separated by ";": tax 8 (at most 8%),
            build library, income 2 (euros a day for everyone), no curfew, no decree.
    """
    run, found = ctx.deps, current()
    if not found:
        raise Refused("No election is open.")
    if run.slug not in found["candidates"]:
        found["candidates"].append(run.slug)
        found["votes"][run.slug] = run.slug
    given = election_promises.parse(f"{promises}; {pitch}")
    found.setdefault("promises", {})[run.slug] = given
    save(found)
    listed = ", ".join(election_promises.say(p) for p in given)
    vow = f" They promise: {listed}." if listed else ""
    events.record(run, "candidate", f"{agents.name_of(run.slug)} stands for governor: {pitch}{vow}",
                  data={"reach": "village"})  # fmt: skip
    note = f" You promised: {listed}. The village will check." if listed else (
        f" You made no promise the village can check ({election_promises.HELP}).")  # fmt: skip
    return "You are a candidate. Your own vote is counted for you." + note


async def vote_for_governor(ctx: RunContext[TurnRun], candidate: str) -> str:
    """Vote in the open election for governor.

    Args:
        candidate: Who you vote for.
    """
    run, found = ctx.deps, current()
    slug = agents.slug_for(candidate)
    if not found or slug not in (found or {}).get("candidates", []):
        names = ", ".join(agents.name_of(c) for c in (found or {}).get("candidates", []))
        raise Refused(f"Candidates: {names or 'none yet'}.")
    found["votes"][run.slug] = slug
    save(found)
    events.record(run, "voted", f"{agents.name_of(run.slug).split()[0]} voted in the election.")
    return "Your vote is counted."


def _close(found: dict, round_no: int) -> None:
    found["status"] = "closed"
    save(found)
    tally = Counter(found["votes"].values()).most_common()
    sitting, won = town.holder("mayor"), None
    if not tally:
        text = "Nobody stood, so the office stays as it is."
    elif len(tally) > 1 and tally[0][1] == tally[1][1] and sitting:
        text = f"A tie: {agents.name_of(sitting)} stays governor."
        world_state.set_value("term_start", round_no)
    else:
        winner = won = tally[0][0]
        left = seats.take("mayor", winner, round_no)  # one villager, one seat
        town.set_office("mayor", winner, round_no)
        world_state.set_value("term_start", round_no)
        election_promises.begin(winner, found.get("promises", {}).get(winner, []), round_no)
        counts = ", ".join(f"{agents.name_of(s)} {n}" for s, n in tally)
        text = f"{agents.name_of(winner)} is elected governor ({counts})."
        if left:
            text += f" They leave the seat of {' and '.join(left)}."
    events.append(round_no, "election_result", actor="clerk", place="town_hall",
                  text=f"The Clerk announces: {text}",
                  data={"reach": "village", "public_record": True, "winner": won})  # fmt: skip


def remind(found: dict, round_no: int) -> None:
    """The Clerk calls everyone to vote: the candidates, the turnout and the close."""
    living = sum(1 for body in bodies.all_bodies() if not body.is_dead)
    names = ", ".join(agents.name_of(c) for c in found["candidates"])
    who = f"Candidates: {names}." if names else "Nobody stands yet: anyone may stand."
    events.append(round_no, "clerk_notice", actor="clerk", place="town_hall",
                  text=f"The Clerk calls everyone to vote for governor. {who} "
                  f"{len(found['votes'])} of {living} have voted. Voting closes "
                  f"{village_time.label(found['closes'])}: "
                  "go to the Government Hall and vote (vote_for_governor), or stand.",
                  data={"reach": "village"})  # fmt: skip


def on_round(round_no: int, regime: str) -> None:
    election_promises.watch(round_no)
    found = current()
    if found and round_no >= found["closes"]:
        _close(found, round_no)
        return
    if found and village_time.hour_of(round_no) in REMIND_HOURS and round_no > found["opened"]:
        remind(found, round_no)
    if world_state.get("term_start") is None and town.holder("mayor"):
        world_state.set_value("term_start", round_no)  # a governor from before terms existed
    end = term_end()
    if regime != "democracy" or found:
        return
    if end is not None and round_no >= end:
        open_election(round_no, "the governor's term is over")
    elif not town.holder("mayor") and village_time.hour_of(round_no) == EMPTY_SEAT_HOUR:
        open_election(round_no, "there is no governor")


def _known_as(voter: str, candidate: str) -> str:
    known = "" if voter == candidate else (
        get_relationship_manager().repute_words(voter, candidate))  # fmt: skip
    return agents.name_of(candidate) + (f" (you know them as {known})" if known else "")


def _vows(found: dict, candidate: str) -> str:
    given = found.get("promises", {}).get(candidate)
    return f" [promises {'; '.join(map(election_promises.say, given))}]" if given else ""


def todo(slug: str, round_no: int) -> list[str]:
    found = current()
    if not found or slug in found["votes"]:
        return []
    names = ", ".join(_known_as(slug, c) + _vows(found, c) for c in found["candidates"])
    names = names or "nobody yet"
    return [f"ELECTION for governor, closes {village_time.label(found['closes'])}. Candidates: "
            f"{names}. Stand or vote at the Government Hall."]  # fmt: skip


TOOLS = (
    ToolDef(stand_for_governor, tier="place", places=_HALL, minutes=10),
    ToolDef(vote_for_governor, tier="place", places=_HALL, minutes=2),
)
