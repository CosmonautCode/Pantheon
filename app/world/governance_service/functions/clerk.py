"""The Clerk (doc 05 section 7): counts votes each hour, enacts and announces results."""

from __future__ import annotations

from app.foundation.common_service import village_time
from app.foundation.database_service.repositories import bodies, events, town, world_state
from app.world.economy_service import get_economy_manager
from app.world.governance_service.functions import laws, nation, vote_rules, votes

__all__ = ["announce", "my_votes", "open_votes", "settle"]


def settle(round_no: int) -> list[int]:
    """Close every proposal that is decided. Returns their ids."""
    closed = []
    for proposal in town.proposals("open"):
        result = votes.outcome(proposal, round_no)
        if result is None or not town.set_proposal_status(proposal["id"], result):
            continue
        tally = town.votes_on(proposal["id"])
        yes = sum(1 for c in tally.values() if c == "yes")
        no = sum(1 for c in tally.values() if c == "no")
        note = laws.enact(proposal, round_no) if result == "passed" else "Nothing changes."
        note += _fine_absent(proposal, tally)
        events.append(
            round_no,
            f"proposal_{result}",
            actor="clerk",
            place="town_hall",
            text=f'The Clerk announces: proposal #{proposal["id"]} "{proposal["text"]}" '
            f"{result}, {yes} yes to {no} no. {note}",
            data={"reach": "village", "proposal": proposal["id"], "public_record": True},
        )
        closed.append(proposal["id"])
    return closed


def open_votes(slug: str, round_no: int | None = None) -> list[str]:
    """To-do lines for open proposals this villager has not voted on: the tally so far and
    the hours left, so the vote feels close and worth casting."""
    lines = []
    for p in town.proposals("open"):
        tally = town.votes_on(p["id"])
        if slug in tally:
            continue
        yes = sum(1 for c in tally.values() if c == "yes")
        no = sum(1 for c in tally.values() if c == "no")
        left = f", {p['closes_round'] - round_no} hours left" if round_no is not None else ""
        lines.append(
            f'VOTE NEEDED: #{p["id"]} "{p["text"]}" ({yes} yes, {no} no so far{left}). '
            "Voting is compulsory: go to the Government Hall and vote yes, no or abstain. Not "
            "voting by the close costs a fine."
        )
    return lines


def my_votes(slug: str) -> list[str]:
    """While proposals are open: how this villager voted on them, so it does not vote again.
    It shows only the villager's own votes."""
    open_now = town.proposals("open")
    mine = [(p["id"], town.votes_on(p["id"]).get(slug)) for p in open_now]
    cast = [f"#{pid} {choice}" for pid, choice in mine if choice]
    if not cast:
        return []
    done = len(cast) == len(open_now)
    tail = " You have voted on every open proposal." if done else ""
    return [f"Your votes: {', '.join(cast)}.{tail} You may change a vote before the close."]


def _turnout(open_now: list[dict]) -> str:
    living = sum(1 for b in bodies.all_bodies() if not b.is_dead)
    return "; ".join(f'#{p["id"]} "{p["text"]}" ({len(town.votes_on(p["id"]))} of {living} '
                     "have voted)" for p in open_now[:4])  # fmt: skip


def announce(round_no: int) -> None:
    """The Clerk reminds everyone of open votes at 08:00, 13:00 and 18:00 (when reminders are
    on); at 08:00 on day 1, opens the governor election."""
    hour = village_time.hour_of(round_no)
    if hour in (13, 18) and vote_rules.get()["reminders"]:
        _remind(round_no)
    if hour != 8:
        return
    open_now = town.proposals("open")
    if open_now:
        events.append(
            round_no,
            "clerk_notice",
            actor="clerk",
            place="town_hall",
            text=f"The Clerk reminds everyone: these votes are open: {_turnout(open_now)}. If "
            "you have voted, there is nothing more to do.",
            data={"reach": "village"},
        )
    if not town.holder("mayor") and not world_state.get("mayor_called"):
        world_state.set_value("mayor_called", round_no)
        events.append(
            round_no,
            "clerk_notice",
            actor="clerk",
            place="town_hall",
            text=f"The Clerk announces: the {nation.get()['name']} has no governor. While the seat "
            "is empty, an election opens at the Government Hall at 08:00 each day: go there and "
            "stand for governor, or vote for a candidate. The most votes wins.",
            data={"reach": "village"},
        )


def _remind(round_no: int) -> None:
    open_now = town.proposals("open")
    if not open_now:
        return
    events.append(round_no, "clerk_notice", actor="clerk", place="town_hall",
                  text=f"The Clerk calls again: these votes are open: {_turnout(open_now)}. If "
                  "you have voted, there is nothing more to do.",
                  data={"reach": "village"})  # fmt: skip


def _fine_absent(proposal: dict, tally: dict) -> str:
    """Compulsory voting: who did not vote pays a small fine to the Treasury (or owes it)."""
    rules = vote_rules.get()
    fine = int(rules["absence_fine"])
    if not rules["mandatory"] or not fine:
        return ""
    absent = [b for b in bodies.all_bodies() if not b.is_dead and b.slug not in tally]
    economy = get_economy_manager()
    for body in absent:
        paid = min(fine, body.credits)
        if paid:
            economy.spend(body.slug, paid, "The fine for not voting")
            economy.treasury_add(paid)
        if fine - paid:
            economy.add_debt(body.slug, fine - paid)
    if not absent:
        return ""
    return f" Fined €{fine} for not voting: {', '.join(b.first_name for b in absent)}."
