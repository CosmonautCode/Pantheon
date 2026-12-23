"""Telling what you know (doc 05 section 2): facts move with their source and confidence.

The listener stores a told fact as a memory with ``source_agent`` (the teller), a ``chain``
(who the teller heard it from) and ``confidence`` (the listener's trust in the teller).
"""

from __future__ import annotations

from pydantic_ai import RunContext

from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import ANY_TURN, Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import events
from app.mind.memory_service import get_memory_manager
from app.mind.relationship_service import get_relationship_manager
from app.sim.a2a_service.functions import chatter, common, grounding

__all__ = ["TOOLS", "UNVERIFIED", "ask_about", "store_told", "tell"]

UNVERIFIED = 0.3  # most confidence a heard Treasury or Bank figure gets


async def store_told(
    listener: str, teller: str, fact: str, round_no: int, chain: str | None
) -> float:
    """Save the fact in the listener's memory. Returns the confidence given to it."""
    with agents.use(listener):
        trust = get_relationship_manager().row(teller)["trust"]
        confidence = round(trust / 100, 2)
        if grounding.money_claim(fact):  # money figures heard second-hand are not facts
            confidence = min(confidence, UNVERIFIED)
            fact = f"(unverified, check the Treasury notice) {fact}"
        about = next(
            (p.slug for p in agents.profiles() if p.name.split()[0].lower() in fact.lower()),
            None,
        )
        await get_memory_manager().remember(
            fact,
            round=round_no,
            kind="told",
            source_agent=teller,
            chain=chain,
            about=about,
            confidence=confidence,
        )
    return confidence


async def tell(
    ctx: RunContext[TurnRun], villager: str, fact: str, heard_from: str | None = None
) -> str:
    """Tell a villager here something you know. They will remember you told them.

    Args:
        villager: Who you tell.
        fact: The fact, news or rumour, in one sentence.
        heard_from: If someone told you this, who (so the story keeps its source).
    """
    run = ctx.deps
    body = await common.reach(run, villager)
    common.aim(run, body)
    text = " ".join(fact.split())[:300]
    if not text:
        raise Refused("Tell them something.")
    chain = None
    if heard_from:
        source = agents.slug_for(heard_from)
        chain = agents.name_of(source).split()[0] if source else heard_from.strip()[:40]
    me = agents.name_of(run.slug).split()[0]
    events.record(
        run,
        "told",
        f'{me} told {body.first_name}: "{text}"',
        target=body.slug,
        data={"line": text, "fact": text, "chain": chain},
    )
    chatter.talked(run.slug, body.slug, run.round)
    await store_told(body.slug, run.slug, text, run.round, chain)
    return f"{body.first_name} heard you." + grounding.check(text)


async def ask_about(ctx: RunContext[TurnRun], villager: str, topic: str) -> str:
    """Ask a villager here what they know about something or someone.

    Args:
        villager: Who you ask.
        topic: What you want to know about.
    """
    run = ctx.deps
    body = await common.reach(run, villager)
    common.aim(run, body)
    me = agents.name_of(run.slug).split()[0]
    line = f"What do you know about {topic.strip()}?"
    events.record(
        run,
        "asked",
        f'{me} asked {body.first_name}: "{line}"',
        target=body.slug,
        data={"line": line},
    )
    return f"You asked {body.first_name}."


TOOLS = (
    ToolDef(tell, minutes=5, kinds=ANY_TURN),
    ToolDef(ask_about, minutes=2, kinds=ANY_TURN),
)
