"""Who rules, said plainly: the governor's own briefing, and the Clerk's founding announcement.

A governor chosen at the start is often not the villager who wants the office (a golfer, a
fisherwoman), and their persona says nothing of it. The briefing goes into the "Who you are"
part of their prompt for as long as they hold the office, so they know they must rule, and how
their government works. The founding announcement tells the whole village, at the first hour,
what the government is and who is in charge.
"""

from __future__ import annotations

from app.foundation.common_service import agents
from app.foundation.database_service.repositories import events, town
from app.world.governance_service.functions import nation
from app.world.village_service import get_village_manager

__all__ = ["announce_founding", "governor_lines", "style_words"]

_STYLE = {
    "democracy": "a democracy",
    "emergency rule": "under emergency rule",
    "dictatorship": "a dictatorship",
    "communism": "a communist state",
}
_HOW = {
    "democracy": "The villagers vote on laws and elect the governor, and they can recall a "
    "governor who fails them.",
    "emergency rule": "There are no elections: the governor governs alone until the emergency "
    "ends.",
    "dictatorship": "The governor rules by decree. There are no votes, and the governor's word "
    "is law.",
    "communism": "Every job is a state job paid by the Treasury, and every shop's takings go to "
    "the Treasury. The state sets prices and shares the wealth.",
}
_DUTY = {
    "democracy": "Govern for the villagers: they elected you and can vote you out.",
    "emergency rule": "Nobody can vote you out while the emergency lasts, so the island depends "
    "on you alone.",
    "dictatorship": "You answer to nobody, but if you do nothing the island falls apart, and a "
    "petition of enough villagers can force an election.",
    "communism": "You run the state economy: keep wages paid, food reaching everyone and the "
    "Treasury from running dry.",
}


def style_words(style: str) -> str:
    return _STYLE.get(style, style)


def _offices() -> str:
    found = [(office, town.holder(office)) for office in ("treasurer", "constable")]
    named = [f"{agents.name_of(slug)} is {office}" for office, slug in found if slug]
    return f" {', '.join(named)}." if named else ""


def governor_lines(slug: str) -> list[str]:
    """The governor's briefing, for the "Who you are" part of the prompt. Empty for others."""
    if not slug or town.holder("mayor") != slug:
        return []
    style = get_village_manager().government_style()
    name = nation.get()["name"]
    return [
        f"YOU ARE THE GOVERNOR of the {name}, which is {style_words(style)}. "
        f"{_HOW.get(style, '')} You hold the office now: governing is your first job, before "
        "your usual life.",
        f"{_DUTY.get(style, '')} Each day, look at your desk (your to-do): set the tax, spend "
        "the Treasury on aid and repairs, post public jobs and appoint officers. The Clerk tells "
        "the village at 18:00 what you did, and a day with nothing done is reported too.",
    ]


def announce_founding(round_no: int) -> None:
    """At the first hour of a new world: everyone hears what the government is and who leads."""
    style = get_village_manager().government_style()
    name, governor = nation.get()["name"], town.holder("mayor")
    if governor:
        lead = f"{agents.name_of(governor)} is the governor and is in charge."
    else:
        lead = "There is no governor yet: an election opens at the Government Hall at 08:00."
    text = (f"The Clerk announces: the {name} is {style_words(style)}. {lead}{_offices()} "
            f"{_HOW.get(style, '')}")  # fmt: skip
    events.append(round_no, "clerk_notice", actor="clerk", place="town_hall", text=text.strip(),
                  data={"reach": "village", "public_record": True})  # fmt: skip
