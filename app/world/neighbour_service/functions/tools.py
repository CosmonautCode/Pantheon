"""What our governor can do about other nations (Malden and Altis), and what the radio brings in."""

from __future__ import annotations

from pydantic_ai import RunContext

from app.foundation.common_service import village_time
from app.foundation.common_service.models.tools import Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import events, town
from app.world.neighbour_service.functions import altis_letters, letters, treaties
from app.world.neighbour_service.functions import state as store

__all__ = ["TOOLS", "answer_letter", "contact", "end_treaty", "flags", "offer_treaty", "todo"]

_MAYOR = frozenset({"office:mayor", "neighbour"})
_WHERE = frozenset({"town_hall", "radio_station"})


def _nation(text: str) -> str:
    found = next((n for n in store.NATIONS if n in text.strip().lower()), None)
    if found is None:
        raise Refused("Say which nation: malden or altis.")
    return found


def _kind(text: str, nation: str) -> str:
    kinds = treaties.kinds_of(nation)
    found = next((k for k in kinds if k in text.strip().lower()), None)
    if found is None:
        raise Refused(f"A treaty with {nation.title()} is one of: {', '.join(kinds)}.")
    return found


_ANSWER = {"malden": letters.answer, "altis": altis_letters.answer}


def _waiting() -> list[str]:
    return [n for n in store.NATIONS if store.load(n)["letter"]]


async def answer_letter(ctx: RunContext[TurnRun], agree: bool, nation: str = "") -> str:
    """As governor: answer the letter that waits from another nation.

    Args:
        agree: True to do what they ask, false to refuse.
        nation: malden or altis (needed only when both have written).
    """
    waiting = _waiting()
    who = _nation(nation) if nation.strip() else waiting[0] if len(waiting) == 1 else None
    if who is None:
        raise Refused("Letters wait from Malden and from Altis. Say which: malden or altis.")
    state = store.load(who)
    text = _ANSWER[who](state, agree, ctx.deps.round)
    store.save(state)
    return text


async def offer_treaty(ctx: RunContext[TurnRun], nation: str, kind: str) -> str:
    """As governor: offer a nation a treaty. Malden: trade (no tariffs, cheaper goods, better
    prices), aid (each helps the other in need) or fishing (they pay €10 a day to fish our water).
    Altis: aid (its help a fifth cheaper) or trade (goods 10% cheaper, ours 10% dearer).

    Args:
        nation: malden or altis.
        kind: the treaty, as above.
    """
    who = _nation(nation)
    kind, state = _kind(kind, who), store.load(who)
    if kind in treaties.in_force(who):
        raise Refused(f"The {kind} treaty with {state['name']} is already in force.")
    if state["regard"] <= -30 or not treaties.takes(state, kind):
        leader = state["governor"]["name"]
        return f"{leader} of {state['name']} answers: not now. We do not know you well enough."
    treaties.sign(state, kind, ctx.deps.round)
    store.save(state)
    return f"They agree. The {kind} treaty with {state['name']} is signed."


async def end_treaty(ctx: RunContext[TurnRun], nation: str, kind: str) -> str:
    """As governor: break a treaty with a nation. They will not like it.

    Args:
        nation: malden or altis.
        kind: the treaty to end.
    """
    who = _nation(nation)
    kind, state = _kind(kind, who), store.load(who)
    if kind not in treaties.in_force(who):
        raise Refused(f"There is no {kind} treaty with {state['name']} to end.")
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
    return (f"{state['name']} answers. {feels}. Speaker {state['governor']['name']} leads "
            f"{state['people']} people there. They have food for {round(state['food'])} days."
            f"{trouble}{tariff}")  # fmt: skip


def flags(run: TurnRun) -> set[str]:
    if not store.active() or town.holder("mayor") != run.slug:
        return set()
    return {"neighbour", "abroad_letter"} if _waiting() else {"neighbour"}


def todo(slug: str) -> list[str]:
    """The governor alone reads the letters that wait."""
    if not store.active() or town.holder("mayor") != slug:
        return []
    found = []
    for nation in _waiting():
        letter = store.load(nation)["letter"]
        until = village_time.label(letter["until"])
        found.append(f"LETTER FROM {nation.upper()}: {letter['text']} Answer with answer_letter "
                     f"(nation {nation}) before {until}.")  # fmt: skip
    return found


TOOLS = (
    ToolDef(answer_letter, tier="situational", needs=frozenset({"abroad_letter"}), minutes=10),
    ToolDef(offer_treaty, tier="place", places=_WHERE, needs=_MAYOR, minutes=15),
    ToolDef(end_treaty, tier="place", places=_WHERE, needs=_MAYOR, minutes=10),
)
