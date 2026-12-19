"""Background writing between turns, at low priority (HyenaBot's diary and self-care jobs).

- ``nightly_diary``: the agent writes about its day from what it observed.
- ``self_care``: old memories are merged into a few summaries, so recall stays sharp.
"""

from __future__ import annotations

import logging
from collections.abc import Callable

from app.agent.llm_service import get_llm_manager
from app.agent.llm_service.service import GenerationRequest, LlmError, Sampling
from app.foundation.common_service import agents, village_time
from app.foundation.database_service.repositories import journal, observations
from app.mind.memory_service import get_memory_manager

__all__ = ["SELF_CARE_BATCH", "nightly_diary", "self_care"]

logger = logging.getLogger(__name__)
SELF_CARE_BATCH = 30


async def _write(instructions: str, text: str, max_tokens: int) -> str | None:
    request = GenerationRequest(
        user_text=text, instructions=instructions,
        sampling=Sampling(temperature=0.7, max_tokens=max_tokens), retry_rate_limit=False,
    )  # fmt: skip
    try:
        result = await get_llm_manager().generate(request)
    except LlmError as err:
        logger.warning("Background writing for %s failed: %s", agents.current(), err)
        return None
    return result.output_text.strip() or None


async def nightly_diary(
    round_no: int, *, extra: str = "", read: Callable[[str], str] | None = None
) -> int | None:
    """The diary entry for the day that just ended. Returns its id. ``extra`` adds to what is
    asked of the writer, and ``read`` takes its answer out of the entry (an ambition, plan 39)."""
    day = village_time.day_of(round_no) - 1 or 1
    seen = observations.recent(limit=80, since_round=round_no - 24)
    if not seen:
        return None
    me = agents.profile()
    lines = "\n".join(f"{village_time.label(o['round'])}: {o['text']}" for o in seen)
    text = await _write(
        f"{me.persona}\nWrite tonight's diary entry: 4 to 8 plain sentences, first person, "
        f"about what happened to you today and how you feel about the people involved.{extra}",
        lines, 500,
    )  # fmt: skip
    if text is not None and read is not None:
        text = read(text)
    if not text:
        return None
    return journal.add_diary(day, "night", text, round_no)


async def self_care(round_no: int) -> int:
    """Merge the oldest memories into summaries. Returns how many were merged."""
    memory = get_memory_manager()
    old = [m for m in memory.all() if m.kind != "summary"][:SELF_CARE_BATCH]
    if len(old) < 8:
        return 0
    me = agents.profile()
    listing = "\n".join(f"- {memory.describe(m)}" for m in old)
    text = await _write(
        f"{me.persona}\nYou are tidying your memories at home. Merge these into at most 6 "
        "short lines, one per line, keeping who told you what. No other text.",
        listing, 600,
    )  # fmt: skip
    if text is None:
        return 0
    for line in [ln.strip("- ").strip() for ln in text.splitlines() if ln.strip()][:6]:
        await memory.remember(line, round=round_no, kind="summary")
    return memory.archive([m.id for m in old])
