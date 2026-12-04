"""The day in brief: at 06:00 the Printer writes a summary of the village day that ended,
from the log. Kept in ``world_state`` as ``summary:<day>`` for the Overview.
"""

from __future__ import annotations

import logging

from app.agent.llm_service import get_llm_manager
from app.agent.llm_service.service import GenerationRequest, LlmError, Sampling
from app.foundation.common_service import village_time
from app.foundation.database_service.repositories import events, world_state
from app.foundation.events_service import get_event_hub

__all__ = ["SUMMARY_HOUR", "summarise_due"]

logger = logging.getLogger(__name__)
SUMMARY_HOUR = 6
_SKIP = {"moved", "ate", "drank", "woke", "slept", "arrived", "voted", "sat", "fished",
         "studied", "worked", "watched_sea", "picked_flowers"}  # fmt: skip
_INSTRUCTIONS = (
    "You write the daily log of an island village simulation for its overseer. From the "
    "events, write 5 to 9 short bullet lines with the key things that happened: who did what "
    "with whom, conflicts, deals, votes, health troubles, mood of the village. Only what the "
    "events say. Plain English, names as given."
)


async def summarise_due(round_no: int) -> bool:
    if village_time.hour_of(round_no) != SUMMARY_HOUR or round_no < village_time.ROUNDS_PER_DAY:
        return False
    day = village_time.day_of(round_no) - 1
    if world_state.get(f"summary:{day}"):
        return False
    first = village_time.round_at(day, 0)  # days run midnight to midnight
    lines = [
        f"{village_time.label(e['round'])}: {e['text']}"
        for e in events.latest(3000)
        if first <= e["round"] < first + 24 and e["kind"] not in _SKIP and e["text"]
    ]
    get_event_hub().publish("system.status", state="summary",
                            text=f"Writing the summary of day {day}.")  # fmt: skip
    text = "A quiet day: nothing of note happened."
    if lines:
        request = GenerationRequest(
            user_text="\n".join(lines[-250:]), instructions=_INSTRUCTIONS,
            sampling=Sampling(temperature=0.3, max_tokens=700), retry_rate_limit=False,
        )  # fmt: skip
        try:
            text = (await get_llm_manager().generate(request)).output_text or text
        except LlmError as err:
            logger.warning("Day summary failed: %s", err)
            text = "The summary could not be written (the model failed). Events:\n" + "\n".join(
                lines[:20]
            )
    world_state.set_value(f"summary:{day}", text)
    return True
