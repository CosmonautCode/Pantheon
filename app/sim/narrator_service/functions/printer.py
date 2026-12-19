"""The Printer (doc 08): at 07:00 each day, the front page from yesterday's public life."""

from __future__ import annotations

import logging

from app.agent.llm_service import get_llm_manager
from app.agent.llm_service.service import GenerationRequest, LlmError, Sampling
from app.foundation.common_service import village_time
from app.foundation.database_service.repositories import events, public
from app.foundation.events_service import get_event_hub
from app.sim.narrator_service.functions import news
from app.world.governance_service import get_governance_manager
from app.world.map_service import get_map_manager
from app.world.village_service import get_village_manager

__all__ = ["PRINT_HOUR", "print_due"]

logger = logging.getLogger(__name__)
PRINT_HOUR = 7
_NEWS = news.BIG | {
    "collapsed", "project_started", "event_proposed", "occasion_booked", "occasion_moved",
    "occasion_cancelled", "promise_broken", "price_hike", "salary_unpaid", "upkeep_warning",
}  # fmt: skip
_INSTRUCTIONS = (
    "You are the Printer, who sets the village's morning paper, THE DAILY GATE. Write the front "
    "page from the notes: a headline, then 3 to 6 short plain paragraphs. Report only what the "
    "notes say. No invented facts, quotes or names."
)


def _notes(round_no: int) -> list[str]:
    lines = [f"{village_time.label(e['round'])}: {e['text']}" for e in events.latest(400)
             if e["kind"] in _NEWS and e["round"] >= round_no - 24]  # fmt: skip
    lines += [f"Article by a villager, \"{a['title']}\": {a['text'][:400]}"
              for a in public.articles_since(round_no - 24)]  # fmt: skip
    return lines


async def print_due(round_no: int) -> bool:
    day = village_time.day_of(round_no)
    if village_time.hour_of(round_no) != PRINT_HOUR or public.newspaper(day):
        return False
    get_event_hub().publish(
        "system.status", state="printer", text="The Printer is setting the morning paper."
    )
    notes = _notes(round_no)
    text = "A quiet day in the village. Nothing to report." if not notes else "\n".join(notes)
    if notes:
        request = GenerationRequest(
            user_text="\n".join(notes), instructions=_INSTRUCTIONS,
            sampling=Sampling(temperature=0.5, max_tokens=700), retry_rate_limit=False,
        )  # fmt: skip
        try:
            text = (await get_llm_manager().generate(request)).output_text or text
        except LlmError as err:
            logger.warning("The Printer could not write the paper: %s", err)
    maps = get_map_manager()
    days = maps.forecast(get_village_manager().seed(), round_no)
    outlook = ", ".join(
        f"day {day + d}: {maps.describe_weather(k).split(' (')[0]}" for d, k in days
    )
    text += f"\n\nWEATHER OUTLOOK (right four times in five): {outlook}."
    poll = get_governance_manager().election_poll(round_no)
    text += f"\n\n{poll}" if poll else ""
    text += "\n\n" + get_governance_manager().treasury_notice(round_no)
    public.save_newspaper(day, text, round_no)
    events.append(round_no, "newspaper", actor="printer", place="press",
                  text="The morning paper is out at the Press, the Square and the Cafe.",
                  data={"reach": "village"})  # fmt: skip
    return True
