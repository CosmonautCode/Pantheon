"""The end of a world (doc 34 section 3): it ends when no villager is left alive on the island.

The user's own villager (the player) does not count, and a villager who left the island is
gone. When the world ends, it is paused, nothing more is played (no turns, no newspaper, no
boat), and the reason is saved in ``world_state["ending"]``. Reviving a villager or bringing a
newcomer clears the ending; the old one stays in ``world_state["endings"]``.

The Overseer may also let the empty island run on (``carry_on``): the hours pass with nobody on
it, the buildings wear and the plants take over, and it does not end again until villagers have
lived there once more.
"""

from __future__ import annotations

import json
from collections import Counter
from typing import Any

from app.foundation.common_service import agents, village_time
from app.foundation.database_service.repositories import bodies, events, world_state
from app.foundation.events_service import get_event_hub
from app.world.disaster_service import get_disaster_manager
from app.world.village_service import get_village_manager

__all__ = ["active", "carry_on", "check", "clear", "current", "deserted", "reason"]

_RUNS_EMPTY = "runs_empty"  # world_state: the Overseer let the empty island run on

# The cause of death as the ``died`` event gives it, in the words of the ending.
_CAUSES = (("health gave out", "of hunger or illness"), ("without energy", "of exhaustion"),
           ("killed", "by violence"), ("hurt", "by violence"), ("beaten", "by violence"),
           ("shoved", "by violence"), ("fire", "in a fire"), ("shot", "shot by soldiers"),
           ("turned", "in the outbreak"), ("Themis", "by the will of Themis"))  # fmt: skip


def current() -> dict[str, Any] | None:
    raw = world_state.get("ending")
    return json.loads(raw) if raw else None


def active() -> bool:
    return bool(world_state.get("ending"))


def _alive_on_island() -> list:
    """Doc 35: a zombie is not alive; a villager who left (evacuated) is gone."""
    return [b for b in bodies.all_bodies() if not agents.is_player(b.slug)
            and not b.is_dead and b.status not in ("away", "zombie")]  # fmt: skip


def deserted() -> bool:
    """Nobody is left alive on the island."""
    return not _alive_on_island()


def check(round_no: int) -> bool:
    """After a round: end the world when no villager is left. True when it has ended."""
    if active():
        return True
    if not deserted():
        if world_state.get(_RUNS_EMPTY):
            world_state.set_value(_RUNS_EMPTY, "")  # villagers live here again
        return False
    known = [b for b in bodies.all_bodies() + bodies.removed() if not agents.is_player(b.slug)]
    if not known or world_state.get(_RUNS_EMPTY):
        return False
    found = {"round": round_no, "day": village_time.day_of(round_no), "reason": reason()}
    world_state.set_value("ending", json.dumps(found))
    get_village_manager().set_paused(True)
    events.append(round_no, "world_ended", actor="clerk", place="graveyard",
                  text=found["reason"], data={"reach": "village"})  # fmt: skip
    get_event_hub().publish("world.ended", **found)
    return True


def _cause(why: str) -> str:
    return next((words for key, words in _CAUSES if key in why), "of other causes")


def reason() -> str:
    """'Every villager has died. 15 of hunger or illness, 1 by violence. The last was Jonas
    Hale, on day 10.'"""
    died = events.latest(500, kind="died") + events.latest(100, kind="faded")
    died.sort(key=lambda e: e["id"])
    gone = [b for b in bodies.all_bodies() if b.status == "away" and not agents.is_player(b.slug)]
    walking = [b for b in bodies.all_bodies() if b.status == "zombie"]
    if walking:  # doc 35: the outbreak
        return (f"The dead walk the island. {len(walking)} zombies remain: "
                f"{', '.join(b.first_name for b in walking)}.")  # fmt: skip
    evacuation = get_disaster_manager().evacuation()
    if evacuation:  # doc 35: everyone who could leave has left
        day = village_time.day_of(evacuation["round"])
        return (f"The island was evacuated on day {day}. {len(evacuation['left'])} villagers "
                f"left, {len(died)} died.")  # fmt: skip
    if not died:
        return "Every villager has left the island."
    causes = Counter(_cause(e["data"].get("why", "")) for e in died)
    parts = ", ".join(f"{n} {words}" for words, n in causes.most_common())
    last = died[-1]
    left = f" {len(gone)} left the island." if gone else ""
    return (
        f"Every villager has died. {parts}.{left} The last was "
        f"{agents.name_of(last['actor'])}, on day {village_time.day_of(last['round'])}."
    )


def carry_on() -> None:
    """The empty island runs on: the ending moves into the history."""
    clear()
    world_state.set_value(_RUNS_EMPTY, "1")


def clear() -> None:
    """A villager lives again: the ending moves into the history and the world may play."""
    world_state.set_value(_RUNS_EMPTY, "")
    found = current()
    if found is None:
        return
    history = json.loads(world_state.get("endings") or "[]")
    history.append(found)
    world_state.set_value("endings", json.dumps(history))
    world_state.set_value("ending", "")
    world_state.set_value("ending_stats", "")
