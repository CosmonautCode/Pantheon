"""Each nation's day, at 05:00, before our boat comes in: Malden's figures move and it acts, and
Altis has its day and its letters."""

from __future__ import annotations

from typing import Any

from app.foundation.common_service import seeded, village_time
from app.foundation.database_service.repositories import events, world_state
from app.world.economy_service import get_economy_manager
from app.world.map_service import get_map_manager
from app.world.neighbour_service.functions import altis, altis_letters, letters, model, treaties
from app.world.neighbour_service.functions import state as store

__all__ = ["HOUR", "on_round", "take_arrivals"]

HOUR = 5
_CLOSE_AT, _CLOSED_FOR = -55, 72  # the regard at which they close the sea, and for how long
_HELP_EVERY = 5 * village_time.ROUNDS_PER_DAY


def _traded(round_no: int) -> int:
    """How much our boat trade was worth to them in the last day, roughly."""
    day = round_no - village_time.ROUNDS_PER_DAY
    return 8 * len(events.since(day, frozenset({"exported", "wholesale", "bought"})))


def _act(state: dict[str, Any], round_no: int) -> None:
    """What they do without asking: close the sea, drop a tariff, or send help."""
    name, regard = state["name"], state["regard"]
    if regard <= _CLOSE_AT and state["closed_until"] <= round_no:
        state["closed_until"] = round_no + _CLOSED_FOR
        for kind in list(state["signed"]):
            treaties.end(state, kind, round_no, by_us=False, why=f"{name} wants no more of us.")
        store.tell(state, round_no, "abroad_news", f"{name} closes its water to our boat for three "
                   "days. Everything from outside costs more.")  # fmt: skip
        store.change_regard(state, 15)  # it is done: their anger cools
    elif state["tariff"] and regard >= 0:
        state["tariff"] = 0
        store.tell(state, round_no, "abroad_news", f"{name} drops its tariff on our boat.")
    poor = get_economy_manager().treasury() < letters.GIFT
    helped = state.get("helped", -_HELP_EVERY)
    if ("aid" in state["signed"] and poor and state["money"] >= 2 * letters.GIFT
            and round_no - helped >= _HELP_EVERY):  # fmt: skip
        state["money"] -= letters.GIFT
        state["helped"] = round_no
        get_economy_manager().pay("mainland", "treasury", letters.GIFT, f"Aid from {name}")
        store.tell(state, round_no, "abroad_news", f"{name} keeps its word: it sends €"
                   f"{letters.GIFT} to our Treasury.")  # fmt: skip


def on_round(round_no: int) -> None:
    if not store.active() or village_time.hour_of(round_no) != HOUR:
        return
    state = store.load()
    rng = seeded.rng(world_state.get_int("seed", 7), round_no, "neighbour")
    treaties.notice_broken(state, round_no)
    for text in model.advance(state, rng, winter=get_map_manager().is_winter(round_no),
                              trade=_traded(round_no)):  # fmt: skip
        store.tell(state, round_no, "abroad_news", text)
    treaties.daily(state, round_no)
    _act(state, round_no)
    letters.expire(state, round_no)
    letters.open_one(state, round_no)
    store.save(state)
    _altis(round_no)


def _altis(round_no: int) -> None:
    state = store.load("altis")
    rng = seeded.rng(world_state.get_int("seed", 7), round_no, "altis")
    treaties.notice_broken(state, round_no)
    altis.day(state, round_no, rng)
    altis_letters.expire(state, round_no)
    altis_letters.open_one(state, round_no, rng)
    store.save(state)


def take_arrivals() -> int:
    """How many people from there are to come ashore now (asked for once)."""
    state = store.load()
    waiting = state["arrivals"]
    if waiting:
        store.save({**state, "arrivals": 0})
    return waiting
