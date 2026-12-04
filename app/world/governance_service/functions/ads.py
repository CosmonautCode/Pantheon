"""Want ads on the Square board (plan 14 E20): "Need bread, pay £4", "Selling fish, £2".
An open ad shows in the to-do of villagers who could meet it: they carry the item named, or
have the skill. Ads expire after a day."""

from __future__ import annotations

import json

from pydantic_ai import RunContext

from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import bodies, events, items, world_state

__all__ = ["LIFE", "TOOLS", "open_ads", "post_offer", "post_want", "todo"]

LIFE = 24
_SKILLS = ("medicine", "farming", "crafting", "cooking", "writing", "trading")


def open_ads(round_no: int) -> list[dict]:
    return [a for a in json.loads(world_state.get("ads") or "[]") if a["round"] + LIFE > round_no]


def _post(run: TurnRun, kind: str, text: str) -> str:
    if not text.strip():
        raise Refused("Say what you need or offer.")
    found = open_ads(run.round)
    ad = {"id": max([a["id"] for a in found] or [0]) + 1, "slug": run.slug, "kind": kind,
          "text": text.strip()[:160], "round": run.round}  # fmt: skip
    world_state.set_value("ads", json.dumps([*found, ad]))
    word = "wants" if kind == "want" else "offers"
    events.record(run, "ad_posted", f"{agents.name_of(run.slug).split()[0]} {word}: {ad['text']}",
                  data={"reach": "village", "ad": ad["id"]})  # fmt: skip
    return f"Your ad #{ad['id']} is on the Square board for a day."


async def post_want(ctx: RunContext[TurnRun], text: str) -> str:
    """Pin a want ad on the Square board: what you need and what you will pay.

    Args:
        text: For example "Need bread, pay £4".
    """
    return _post(ctx.deps, "want", text)


async def post_offer(ctx: RunContext[TurnRun], text: str) -> str:
    """Pin an offer on the Square board: what you sell or can do, and the price.

    Args:
        text: For example "Selling fish, £2 each".
    """
    return _post(ctx.deps, "offer", text)


def todo(slug: str, round_no: int) -> list[str]:
    body = bodies.get(slug)
    if body is None:
        return []
    have = {i["kind"].replace("_", " ") for i in items.held(slug)}
    skills = {s for s in _SKILLS if body.skill(s) >= 1}
    lines = []
    for ad in open_ads(round_no):
        if ad["slug"] == slug:
            continue
        text = ad["text"].lower()
        fits = any(k in text for k in have) if ad["kind"] == "want" else False
        fits = fits or any(s in text for s in skills)
        if fits:
            who = agents.name_of(ad["slug"]).split()[0]
            lines.append(f'Board ad #{ad["id"]} from {who}: "{ad["text"]}" (you could help).')
    return lines[:2]


_SQUARE = frozenset({"square"})
TOOLS = (
    ToolDef(post_want, tier="place", places=_SQUARE, minutes=3),
    ToolDef(post_offer, tier="place", places=_SQUARE, minutes=3),
)
