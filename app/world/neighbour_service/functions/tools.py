"""What our governor can do about the other island, and what the radio brings in."""

from __future__ import annotations

from pydantic_ai import RunContext

from app.foundation.common_service import village_time
from app.foundation.common_service.models.tools import Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import events, town
from app.world.neighbour_service.functions import letters, treaties
from app.world.neighbour_service.functions import state as store

__all__ = ["TOOLS", "answer_letter", "contact", "end_treaty", "flags", "offer_treaty", "todo"]

_MAYOR = frozenset({"office:mayor", "neighbour"})
_WHERE = frozenset({"town_hall", "radio_station"})


def _kind(text: str) -> str:
    found = next((k for k in treaties.KINDS if k in text.strip().lower()), None)
    if found is None:
        raise Refused(f"A treaty is one of: {', '.join(treaties.KINDS)}.")
    return found


async def answer_letter(ctx: RunContext[TurnRun], agree: bool) -> str:
    """As governor: answer the letter from the other island.

    Args:
        agree: True to do what they ask, false to refuse.
    """
    state = store.load()
    text = letters.answer(state, agree, ctx.deps.round)
    store.save(state)
    return text


async def offer_treaty(ctx: RunContext[TurnRun], kind: str) -> str:
    """As governor: offer the other island a treaty. trade: no tariffs, cheaper goods and better
    prices. aid: each helps the other in need. fishing: they pay €10 a day to fish our water.

    Args:
        kind: trade, aid or fishing.
    """
    kind, state = _kind(kind), store.load()
    if kind in treaties.in_force():
        raise Refused(f"The {kind} treaty is already in force.")
    if state["regard"] <= -30 or not treaties.takes(state, kind):
        who = state["governor"]["name"]
        return f"{who} of {state['name']} answers: not now. We do not know you well enough."
    treaties.sign(state, kind, ctx.deps.round)
    store.save(state)
    return f"They agree. The {kind} treaty with {state['name']} is signed."


async def end_treaty(ctx: RunContext[TurnRun], kind: str) -> str:
    """As governor: break a treaty with the other island. They will not like it.

    Args:
        kind: trade, aid or fishing.
    """
    kind, state = _kind(kind), store.load()
    if kind not in treaties.in_force():
        raise Refused(f"There is no {kind} treaty to end.")
    treaties.end(state, kind, ctx.deps.round, by_us=True, why="Our governor ended it.")
    store.save(state)
    return f"The {kind} treaty is over."


_FEELS = ((-50, "They sound angry with us"), (-10, "They sound cold"), (25, "They sound civil"),
          (101, "They sound glad to hear from us"))  # fmt: skip


def contact(run: TurnRun, message: str) -> str:
    """Somebody on our radio. Once a day a friendly word is worth something."""
    if not store.active():
        return "Only static answers. Perhaps another day, perhaps another frequency."
    state, day = store.load(), village_time.day_of(run.round)
    if state.get("radio_day") != day:
        state["radio_day"] = day
        store.change_regard(state, 3)
        store.save(state)
    events.record(run, "radio_contact", f"The radio: {state['name']} answers.",
                  data={"message": message[:200]})  # fmt: skip
    feels = next(words for limit, words in _FEELS if state["regard"] < limit)
    trouble = f" They say {state['trouble']['words']}." if state["trouble"] else ""
    tariff = f" There is a tariff of {state['tariff']}%." if state["tariff"] else ""
    return (f"{state['name']} answers. {feels}. {state['governor']['name']} governs "
            f"{state['people']} people there. They have food for {round(state['food'])} days."
            f"{trouble}{tariff}")  # fmt: skip


def flags(run: TurnRun) -> set[str]:
    if not store.active() or town.holder("mayor") != run.slug:
        return set()
    return {"neighbour", "abroad_letter"} if store.load()["letter"] else {"neighbour"}


def todo(slug: str) -> list[str]:
    """The governor alone reads the letter that waits."""
    if not store.active() or town.holder("mayor") != slug:
        return []
    letter = store.load()["letter"]
    if not letter:
        return []
    return [f"LETTER FROM ABROAD: {letter['text']} Answer with answer_letter before "
            f"{village_time.label(letter['until'])}."]  # fmt: skip


TOOLS = (
    ToolDef(answer_letter, tier="situational", needs=frozenset({"abroad_letter"}), minutes=10),
    ToolDef(offer_treaty, tier="place", places=_WHERE, needs=_MAYOR, minutes=15),
    ToolDef(end_treaty, tier="place", places=_WHERE, needs=_MAYOR, minutes=10),
)
