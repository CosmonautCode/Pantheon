"""Conversations (doc 03): two agents in one place take turns, one line each, at most 8."""

from __future__ import annotations

from pydantic_ai import RunContext

from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import ANY_TURN, Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import bodies, events, social_links
from app.sim.a2a_service.functions import common
from app.world.needs_service import get_needs_manager
from app.world.village_service import get_village_manager

__all__ = [
    "MAX_EXCHANGES", "TOOLS", "accept_conversation", "advance", "decline_conversation",
    "end_conversation", "next_up", "start_conversation",
]  # fmt: skip

MAX_EXCHANGES = 8


def _me(run: TurnRun) -> str:
    return agents.name_of(run.slug).split()[0]


def _busy(slug: str) -> bool:
    return bool(social_links.conversations_of(slug, ("asked", "active")))


async def start_conversation(ctx: RunContext[TurnRun], villager: str, topic: str) -> str:
    """Invite a villager here to a proper conversation (a back-and-forth, up to 8 lines each).

    Args:
        villager: Who you want to talk with.
        topic: What about.
    """
    run = ctx.deps
    body = await common.reach(run, villager)
    if get_needs_manager().too_tired_to_talk(body, run.round):
        raise Refused(f"{body.first_name} is too tired to talk tonight. Let them sleep.")
    if _busy(run.slug) or _busy(body.slug):
        raise Refused("One of you is already in a conversation.")
    conv = social_links.start_conversation(run.slug, body.slug, run.place, topic, run.round)
    events.record(
        run, "conversation_asked", f'{_me(run)} asked {body.first_name} to talk about "{topic}".',
        target=body.slug, data={"conversation": conv},
    )  # fmt: skip
    return f"You asked {body.first_name} to talk. They will answer."


def _asked_of(slug: str) -> dict:
    asked = [c for c in social_links.conversations_of(slug, ("asked",)) if c["partner"] == slug]
    if not asked:
        raise Refused("Nobody is waiting to talk with you.")
    return asked[-1]


async def accept_conversation(ctx: RunContext[TurnRun]) -> str:
    """Agree to talk with the villager who asked you."""
    run = ctx.deps
    conv = _asked_of(run.slug)
    social_links.update_conversation(conv["id"], status="active", next_speaker=conv["starter"])
    starter = agents.name_of(conv["starter"]).split()[0]
    events.record(
        run, "conversation_started", f"{_me(run)} and {starter} sat down to talk.",
        target=conv["starter"], data={"conversation": conv["id"]},
    )  # fmt: skip
    return f"You and {starter} begin to talk. Say your line with say_to."


async def decline_conversation(ctx: RunContext[TurnRun]) -> str:
    """Say no to the villager who asked to talk."""
    run = ctx.deps
    conv = _asked_of(run.slug)
    social_links.update_conversation(conv["id"], status="declined")
    return "You decline to talk now."


async def end_conversation(ctx: RunContext[TurnRun]) -> str:
    """End the conversation you are in."""
    run = ctx.deps
    found = social_links.conversations_of(run.slug, ("active",))
    if not found:
        raise Refused("You are not in a conversation.")
    social_links.update_conversation(found[-1]["id"], status="ended")
    events.record(run, "conversation_ended", f"{_me(run)} ended the conversation.")
    return "The conversation is over."


def next_up() -> list[tuple[int, str, str]]:
    """``(conversation, speaker, the text that frames the turn)`` for conversations to play.

    Conversations whose people left, fell asleep, are too tired at night or ran out of lines
    are ended here.
    """
    found, needs = [], get_needs_manager()
    round_no = get_village_manager().current_round()
    for slug in agents.slugs():
        for conv in social_links.conversations_of(slug, ("active",)):
            if conv["starter"] != slug:
                continue
            a, b = bodies.get(conv["starter"]), bodies.get(conv["partner"])
            apart = not a or not b or a.place != b.place or "awake" != a.status or (
                b.status != "awake"
            )  # fmt: skip
            tired = not apart and any(needs.too_tired_to_talk(x, round_no) for x in (a, b))
            if apart or tired or conv["exchanges"] >= MAX_EXCHANGES:
                social_links.update_conversation(conv["id"], status="ended")
                continue
            speaker = conv["next_speaker"]
            other = conv["partner"] if speaker == conv["starter"] else conv["starter"]
            frame = (
                f'You are talking with {agents.name_of(other)} about "{conv["topic"]}" '
                f"(line {conv['exchanges'] + 1} of {MAX_EXCHANGES})."
            )
            found.append((conv["id"], speaker, frame))
    return found


def advance(conversation_id: int) -> None:
    conv = social_links.conversation(conversation_id)
    if not conv or conv["status"] != "active":
        return
    other = conv["partner"] if conv["next_speaker"] == conv["starter"] else conv["starter"]
    social_links.update_conversation(
        conversation_id, exchanges=conv["exchanges"] + 1, next_speaker=other
    )


TOOLS = (
    ToolDef(start_conversation, minutes=1, kinds=frozenset({"regular", "boost", "reaction"})),
    ToolDef(
        accept_conversation, tier="situational", needs=frozenset({"conversation_asked"}),
        minutes=0, kinds=ANY_TURN,
    ),
    ToolDef(
        decline_conversation, tier="situational", needs=frozenset({"conversation_asked"}),
        minutes=0, kinds=ANY_TURN,
    ),
    ToolDef(
        end_conversation, tier="situational", needs=frozenset({"in_conversation"}), minutes=0,
        kinds=ANY_TURN,
    ),
)  # fmt: skip
