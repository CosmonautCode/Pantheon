"""The Press: articles by villagers and the daily paper (doc 08). Each new reader pays the
author €1, €2 with Writing 1 and €3 with Writing 3 (doc 36).
"""

from __future__ import annotations

import json

from pydantic_ai import RunContext

from app.foundation.common_service import agents, village_time
from app.foundation.common_service.models.tools import Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import bodies, events, public, world_state
from app.world.economy_service import get_economy_manager

__all__ = ["TOOLS", "read_newspaper", "write_article"]


async def write_article(ctx: RunContext[TurnRun], title: str, text: str) -> str:
    """Write an article for the Press. It goes into tomorrow's paper; readers pay you
    (more with Writing skill).

    Args:
        title: The headline.
        text: The article, a few plain sentences.
    """
    run = ctx.deps
    body = " ".join(text.split())[:1500]
    if len(body) < 40:
        raise Refused("Write at least a few sentences.")
    aid = public.add_article(run.slug, title.strip()[:120], body, run.round)
    me = agents.name_of(run.slug)
    events.record(run, "article_written", f'{me} wrote an article: "{title.strip()}"',
                  data={"article": aid, "public_record": True})  # fmt: skip
    return f"Article #{aid} is set for the paper."


def _buy_paper(run: TurnRun, day: int) -> None:
    """The first read of a day's paper is bought from the Press (plan 15): it pays its writer."""
    economy = get_economy_manager()
    press = economy.shop_owner("press")
    bought = json.loads(world_state.get(f"paper_{day}") or "[]")
    if not press or press == run.slug or run.slug in bought:
        return
    price = int(economy.rules()["paper_price"])
    reader = bodies.get(run.slug)
    if reader and reader.credits >= price:
        economy.sale(run.slug, press, price, "The morning paper")
        world_state.set_value(f"paper_{day}", json.dumps([*bought, run.slug]))


def _buy_article(run: TurnRun, author: str) -> None:
    """The reader buys it from the writer (plan 15); good writing pays better (doc 36)."""
    reader, writer = bodies.get(run.slug), bodies.get(author)
    level = writer.skill("writing") if writer else 0
    if reader and reader.credits >= 1:
        price = min(reader.credits, 1 + (level + 1) // 2)
        get_economy_manager().sale(run.slug, author, price, "The paper")
    if level >= 2:
        bodies.add_stats(run.slug, mood=2)


async def read_newspaper(ctx: RunContext[TurnRun]) -> str:
    """Read today's paper and the newest articles."""
    run = ctx.deps
    paper = public.newspaper()
    parts = [f"THE DAILY GATE, day {paper['day']}\n{paper['text']}"] if paper else []
    if paper:
        _buy_paper(run, paper["day"])
    for article in public.articles_since(run.round - 36)[-4:]:
        if article["author"] != run.slug and public.add_reader(article["id"], run.slug):
            _buy_article(run, article["author"])
        parts.append(f"{article['title']} (by {agents.name_of(article['author'])}, "
                     f"{village_time.label(article['round'])})\n{article['text']}")  # fmt: skip
    return "\n\n".join(parts) or "There is no paper yet."


_READ_AT = frozenset({"press", "square", "cafe"})
TOOLS = (
    ToolDef(write_article, tier="place", places=frozenset({"press"}), minutes=40),
    ToolDef(read_newspaper, tier="place", places=_READ_AT, minutes=10),
)
