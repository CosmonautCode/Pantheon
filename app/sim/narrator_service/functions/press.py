"""The Press: articles by villagers and the daily paper (doc 08). Each new reader pays the
author £1, from the Press fund.
"""

from __future__ import annotations

from pydantic_ai import RunContext

from app.foundation.common_service import agents, village_time
from app.foundation.common_service.models.tools import Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import bodies, events, public
from app.world.economy_service import get_economy_manager

__all__ = ["TOOLS", "read_newspaper", "write_article"]


async def write_article(ctx: RunContext[TurnRun], title: str, text: str) -> str:
    """Write an article for the Press. It goes into tomorrow's paper; readers pay you.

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


async def read_newspaper(ctx: RunContext[TurnRun]) -> str:
    """Read today's paper and the newest articles."""
    run = ctx.deps
    paper = public.newspaper()
    parts = [f"THE DAILY GATE, day {paper['day']}\n{paper['text']}"] if paper else []
    for article in public.articles_since(run.round - 36)[-4:]:
        if article["author"] != run.slug and public.add_reader(article["id"], run.slug):
            reader = bodies.get(run.slug)
            if reader and reader.credits >= 1:  # the reader buys it from the writer (plan 15)
                get_economy_manager().sale(run.slug, article["author"], 1, "The paper")
        parts.append(f"{article['title']} (by {agents.name_of(article['author'])}, "
                     f"{village_time.label(article['round'])})\n{article['text']}")  # fmt: skip
    return "\n\n".join(parts) or "There is no paper yet."


_READ_AT = frozenset({"press", "square", "cafe"})
TOOLS = (
    ToolDef(write_article, tier="place", places=frozenset({"press"}), minutes=40),
    ToolDef(read_newspaper, tier="place", places=_READ_AT, minutes=10),
)
