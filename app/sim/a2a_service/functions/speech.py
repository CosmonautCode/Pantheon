"""Talking tools (doc 05 section 1): say_to, ask, whisper, speak_to_all, emote."""

from __future__ import annotations

from pydantic_ai import RunContext

from app.foundation.common_service.models.tools import ANY_TURN, Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import bodies, events, social_links
from app.sim.a2a_service.functions import chatter, common, feelings, grounding
from app.world.item_service import get_item_manager

__all__ = ["TOOLS", "ask", "company", "emote", "say_to", "speak_to_all", "whisper"]

EMOTES = ("wave", "smile", "frown", "laugh", "cry", "shrug", "nod", "sigh")
_MAX_CHARS = 400


def _line(text: str) -> str:
    text = " ".join(text.split())
    if not text:
        raise Refused("Say something.")
    return text[:_MAX_CHARS]


def _me(run: TurnRun) -> str:
    body = bodies.get(run.slug)
    return body.first_name if body else run.slug


async def say_to(ctx: RunContext[TurnRun], villager: str, text: str) -> str:
    """Say something to a villager. Others nearby may overhear. If they are not here but still
    where you last saw them, you walk there first.

    Args:
        villager: Who you speak to.
        text: What you say, in your own voice.
    """
    run = ctx.deps
    if common.is_figure(villager) and common.overseer_here(run):
        line = _line(text)
        events.record(run, "said", f'{_me(run)} to the shimmering figure: "{line}"',
                      target="overseer",
                      data={"line": line})  # fmt: skip
        return "You speak to the shimmering figure. It listens."
    body = await common.reach(run, villager)
    common.aim(run, body)
    line = _line(text)
    event_id = events.record(
        run,
        "said",
        f'{_me(run)} to {body.first_name}: "{line}"',
        target=body.slug,
        data={"line": line},
    )
    social_links.answer_questions(run.slug, body.slug)
    chatter.talked(run.slug, body.slug, run.round)
    await feelings.heard(body.slug, run.slug, line, run.round, event_id)
    return f"You said it to {body.first_name}." + grounding.check(line)


async def ask(ctx: RunContext[TurnRun], villager: str, question: str) -> str:
    """Ask a villager a question. It stays open until they answer. If they are not here but still
    where you last saw them, you walk there first.

    Args:
        villager: Who you ask.
        question: The question.
    """
    run = ctx.deps
    body = await common.reach(run, villager)
    common.aim(run, body)
    line = _line(question)
    event_id = events.record(
        run,
        "asked",
        f'{_me(run)} asked {body.first_name}: "{line}"',
        target=body.slug,
        data={"line": line},
    )
    social_links.add_question(run.slug, body.slug, line, run.round)
    chatter.talked(run.slug, body.slug, run.round)
    await feelings.heard(body.slug, run.slug, line, run.round, event_id)
    hint = get_item_manager().stall_hint(run.slug, line)
    return f"You asked {body.first_name}." + grounding.check(line) + hint


async def whisper(ctx: RunContext[TurnRun], villager: str, text: str) -> str:
    """Whisper to a villager here. Only they hear it; others see that you whispered.

    Args:
        villager: Who you whisper to.
        text: What you whisper.
    """
    run = ctx.deps
    body = await common.reach(run, villager)
    if run.place != body.place:
        raise Refused("You must be in the same place to whisper.")
    common.aim(run, body)
    line = _line(text)
    event_id = events.record(
        run,
        "whispered",
        f'{_me(run)} whispered to {body.first_name}: "{line}"',
        target=body.slug,
        public=False,
        data={"line": line, "seen_as": f"{_me(run)} whispered something to {body.first_name}."},
    )
    chatter.talked(run.slug, body.slug, run.round)
    await feelings.heard(body.slug, run.slug, line, run.round, event_id)
    return f"You whispered to {body.first_name}." + grounding.check(line)


async def speak_to_all(ctx: RunContext[TurnRun], text: str) -> str:
    """Speak up so everyone at the Square and nearby hears you.

    Args:
        text: What you announce.
    """
    run = ctx.deps
    line = _line(text)
    events.record(
        run, "announced", f'{_me(run)} announced: "{line}"', data={"line": line, "reach": "shout"}
    )
    return "Your voice carries across the square." + grounding.check(line)


def company(slug: str, place: str) -> bool:
    """Another villager awake at ``place``: only then is a wave or a nod seen."""
    return any(b.slug != slug and b.status == "awake" for b in bodies.at_place(place))


async def emote(ctx: RunContext[TurnRun], kind: str, villager: str | None = None) -> str:
    """Show a feeling with your body: wave, smile, frown, laugh, cry, shrug, nod or sigh.

    Args:
        kind: One of wave, smile, frown, laugh, cry, shrug, nod, sigh.
        villager: Optional: who it is aimed at.
    """
    run = ctx.deps
    kind = kind.strip().lower()
    if not company(run.slug, run.place):  # nobody to see it (or you walked on)
        raise Refused("Nobody is here to see it.")
    if kind not in EMOTES:
        raise Refused(f"Choose one of: {', '.join(EMOTES)}.")
    body = common.here(run, villager, awake=False) if villager else None
    at = f" at {body.first_name}" if body else ""
    events.record(
        run,
        "emoted",
        f"{_me(run)} {kind}s{at}.",
        target=body.slug if body else None,
        data={"emote": kind},
    )
    return f"You {kind}{at}."


TOOLS = (
    ToolDef(say_to, minutes=2, kinds=ANY_TURN),
    ToolDef(ask, minutes=2, kinds=ANY_TURN),
    ToolDef(whisper, minutes=2, kinds=ANY_TURN),
    ToolDef(speak_to_all, tier="place", places=frozenset({"square"}), minutes=5),
    ToolDef(emote, tier="situational", needs=frozenset({"company"}), minutes=1, kinds=ANY_TURN),
)
