"""Government Hall and notice board tools (doc 05 section 7)."""

from __future__ import annotations

from pydantic_ai import RunContext

from app.foundation.common_service import agents, village_time
from app.foundation.common_service.models.tools import Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import events, town
from app.world.governance_service.functions import (
    grants,
    laws,
    proposal_forms,
    requests,
    reserve_warning,
    votes,
)

__all__ = [
    "TOOLS", "comment_on_proposal", "list_proposals", "post_notice", "read_constitution",
    "read_notice_board", "read_public_record", "submit_proposal", "vote",
]  # fmt: skip

_HALL, _SQUARE = frozenset({"town_hall"}), frozenset({"square"})


def _me(run: TurnRun) -> str:
    return agents.name_of(run.slug).split()[0]


async def submit_proposal(
    ctx: RunContext[TurnRun], kind: str, text: str, villager: str | None = None,
    amount: int | None = None, place: str | None = None, tool: str | None = None,
    office: str | None = None, details: str | None = None, foreman_wage: int | None = None,
) -> str:  # fmt: skip
    """Put a proposal to the village vote (see the voting rules: a majority of votes cast).

    Args:
        kind: governor, treasurer, constable or councillor (elect the villager to that
            seat: yourself when you name nobody), law, fund (Treasury pays someone),
            close_place, ban (an action for someone, or villager "everyone"), recipe (a
            new crafting recipe), recall (remove the governor), suspend_elections,
            restore_elections, curfew, punishment, votes_suspended, basic_income (amount),
            state_jobs, price_cap (tool: the item or "meal", amount), wealth_tax (amount:
            percent), repeal (amount: the law's number), or construction (build a place
            the island lacks, or rebuild a destroyed one: place, e.g. "library", "radio
            station", "fire station", "helipad" or "house"; villager: the foreman; amount:
            the builders' daily wage; foreman_wage: the foreman's, usually more as they
            lead), cancel_construction (amount: the project's number; its unspent budget goes
            back to the Treasury), or evacuate (everyone leaves the island for good).
        text: The proposal in one or two sentences, as it would read in the constitution.
        villager: For a seat (default: you), fund and ban: who it is about.
        amount: For fund: how much, in euros.
        place: For close_place: which place (e.g. "market").
        tool: For ban: which action (e.g. "punch"). For recipe: "name: parts", e.g.
            "bench: 3 parts" (a new thing the Workshop can make, once passed).
        office: Not needed: the seat is the kind.
        details: For curfew "from=21, to=6"; punishment "fines=3, detention=4"; wealth_tax
            "threshold=60".
        foreman_wage: For construction: the foreman's daily wage.
    """
    run = ctx.deps
    kind = kind.strip().lower()
    if kind in votes.SEATS:  # a seat is stored as an office proposal for that seat
        kind, office = "office", kind
    elif kind == "office" and not office:  # the older form: the seat in the text
        office = proposal_forms.seat_in(text)
    if kind not in votes.KINDS:
        kinds = [*votes.SEATS, *(k for k in votes.KINDS if k != "office")]
        raise Refused(f"Kinds are: {', '.join(kinds)}.")
    if kind == "office" and not villager:
        villager = agents.name_of(run.slug)  # standing for a seat oneself
    found = proposal_forms.details(kind, villager, amount, place, tool, office, details,
                                   foreman_wage)
    if kind == "fund":
        grants.check_once(found.get("villager"), run.round)
    if requests.only_requests():  # no vote: it goes to the governor (the user's report)
        return requests.file(run, kind, text.strip(), found)
    if kind == "construction":  # a warning first if it would dip into the reserve
        reserve_warning.warn(run.slug, found["build"], found["budget"], run.round)
    pid = votes.submit(run.slug, kind, text.strip(), found, run.round)
    events.record(
        run, "proposal_submitted", f'{_me(run)} proposed #{pid}: "{text.strip()}"',
        data={"reach": "village", "proposal": pid},
    )  # fmt: skip
    return f"Proposal #{pid} is open. Your vote counts as yes."


async def vote(ctx: RunContext[TurnRun], proposal_id: int, choice: str) -> str:
    """Vote on an open proposal.

    Args:
        proposal_id: The proposal's number.
        choice: yes, no or abstain.
    """
    run = ctx.deps
    choice = choice.strip().lower()
    found = town.get_proposal(proposal_id)
    if not found or found["status"] != "open":
        raise Refused(f"There is no open proposal #{proposal_id}.")
    if choice not in ("yes", "no", "abstain"):
        raise Refused("Vote yes, no or abstain.")
    before = town.votes_on(proposal_id).get(run.slug)
    if before == choice:
        raise Refused(f"You already voted {choice} on #{proposal_id}. Your vote stands.")
    town.cast_vote(proposal_id, run.slug, choice)
    # The choice is in the data only: prompts show event text, so nobody sees another's vote.
    events.record(run, "voted", f"{_me(run)} voted on proposal #{proposal_id}.",
                  data={"proposal": proposal_id, "choice": choice})  # fmt: skip
    if before:
        return f"You change your vote on #{proposal_id} from {before} to {choice}."
    return f"Your vote ({choice}) is counted."


async def comment_on_proposal(ctx: RunContext[TurnRun], proposal_id: int, text: str) -> str:
    """Add a public comment to a proposal.

    Args:
        proposal_id: The proposal's number.
        text: Your comment.
    """
    run = ctx.deps
    if not town.get_proposal(proposal_id):
        raise Refused(f"There is no proposal #{proposal_id}.")
    town.add_comment(proposal_id, run.slug, text.strip()[:400], run.round)
    events.record(run, "commented", f'{_me(run)} on proposal #{proposal_id}: "{text.strip()}"')
    return "Your comment is on the record."


async def list_proposals(ctx: RunContext[TurnRun]) -> str:
    """The open proposals and the latest results, and how you voted on each."""
    run = ctx.deps
    lines = []
    for p in town.proposals(limit=12):
        tally = town.votes_on(p["id"])
        yes = sum(1 for c in tally.values() if c == "yes")
        mine = f"you voted {tally[run.slug]}" if run.slug in tally else "you have not voted"
        lines.append(f"#{p['id']} [{p['status']}] {p['text']} ({yes} yes, {len(tally)} votes, "
                     f"by {agents.name_of(p['author'])}; {mine})")  # fmt: skip
        lines += [f"   - {agents.name_of(c['author'])}: {c['text']}"
                  for c in town.comments_on(p["id"])[-2:]]  # fmt: skip
    return "\n".join(lines) or "No proposals yet."


async def read_constitution(ctx: RunContext[TurnRun]) -> str:
    """Read the village laws and offices."""
    found = laws.laws_text()
    return "\n".join(f"- {line}" for line in found) or "The constitution is still empty."


async def read_public_record(ctx: RunContext[TurnRun], villager: str) -> str:
    """Read a villager's public record: rulings, kept and broken promises, loans, offices.

    Args:
        villager: Whose record.
    """
    slug = agents.slug_for(villager)
    if slug is None:
        raise Refused(f"There is nobody called {villager}.")
    found = [e for e in events.latest(400) if e["data"].get("public_record")
             and slug in (e["actor"], e["target"])]  # fmt: skip
    lines = [f"{village_time.label(e['round'])}: {e['text']}" for e in found[-10:]]
    return "\n".join(lines) or f"{agents.name_of(slug)} has a clean record."


async def post_notice(ctx: RunContext[TurnRun], text: str) -> str:
    """Pin a notice on the Square board for everyone to read.

    Args:
        text: The notice.
    """
    run = ctx.deps
    town.add_notice(run.slug, text.strip()[:400], run.round)
    events.record(run, "notice_posted", f'{_me(run)} pinned a notice: "{text.strip()}"')
    return "Your notice is on the board."


async def read_notice_board(ctx: RunContext[TurnRun]) -> str:
    """Read the notices on the Square board."""
    found = town.notices(8)
    return "\n".join(f"- {agents.name_of(n['author'])}: {n['text']}" for n in found) or (
        "The board is bare."
    )


TOOLS = (
    ToolDef(submit_proposal, tier="place", places=_HALL, minutes=15),
    ToolDef(vote, tier="place", places=_HALL, minutes=2),
    ToolDef(comment_on_proposal, tier="place", places=_HALL, minutes=5),
    ToolDef(list_proposals, tier="place", places=_HALL, minutes=2),
    ToolDef(read_constitution, tier="place", places=_HALL, minutes=2),
    ToolDef(read_public_record, tier="place", places=_HALL, minutes=2),
    ToolDef(post_notice, tier="place", places=_SQUARE, minutes=5),
    ToolDef(read_notice_board, tier="place", places=_SQUARE, minutes=2),
)
