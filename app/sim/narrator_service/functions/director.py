"""The Story Director (plan 39, feature 15): no dead days, and no endless misery. When nothing worth
a line in the paper has happened for hours, it plays a spark; when the village has been in trouble
for long, some relief. It decides by rules and the world's seed, never by a model, and the log says
why it acted. How soon it acts is the setting ``DIRECTOR``.

State: ``world_state["director"]`` {played: {key: round}, hard_since, relieved}.
"""

from __future__ import annotations

import json

from app import defaults
from app.foundation.common_service import seeded, village_time
from app.foundation.database_service.repositories import events, world_state
from app.sim.narrator_service.functions import sparks, tension

__all__ = ["LEVELS", "on_round", "view"]

LEVELS = {  # setting: (quiet hours before a spark, the tension that calls for relief)
    "calm": (24, 60), "natural": (12, 75), "dramatic": (5, 90),
}  # fmt: skip
_DAY = range(8, 21)  # sparks come while people are up
_HARD = 12  # hours of high tension before relief
_REST = 24  # hours between two reliefs


def _state() -> dict:
    return {"played": {}, "hard_since": None, "relieved": -_REST,
            **json.loads(world_state.get("director") or "{}")}  # fmt: skip


def _save(state: dict) -> None:
    world_state.set_value("director", json.dumps(state))


def _play(acts: tuple[sparks.Act, ...], state: dict, round_no: int, why: str) -> bool:
    """The first act of a seeded shuffle that may be played again and fits the village."""
    rng = seeded.rng(world_state.get_int("seed", 7), round_no, "director")
    ready = [a for a in acts if round_no - state["played"].get(a.key, -a.wait) >= a.wait
             and (defaults.DIRECTOR == "dramatic" or not a.dramatic)]  # fmt: skip
    for act in rng.sample(ready, len(ready)):
        what = act.play(rng, round_no)
        if what is None:
            continue
        state["played"][act.key] = round_no
        events.append(round_no, "director", actor="director", public=False,
                      text=f"The Story Director: {why}, so {what}.",
                      data={"act": act.key, "why": why})  # fmt: skip
        return True
    return False


def on_round(round_no: int) -> None:
    sparks.end_trades(round_no)
    if defaults.DIRECTOR not in LEVELS:
        return
    quiet_limit, hard_limit = LEVELS[defaults.DIRECTOR]
    state, score = _state(), tension.now(round_no)
    before = json.dumps(state)
    if score < hard_limit:
        state["hard_since"] = None
    elif state["hard_since"] is None:
        state["hard_since"] = round_no
    quiet, since = tension.quiet_for(round_no), state["hard_since"]
    if since is not None and round_no - since >= _HARD:
        if round_no - state["relieved"] >= _REST and _play(
            sparks.RELIEF, state, round_no, f"tension {score} for {round_no - since} hours"
        ):
            state["relieved"] = round_no
    elif since is None and quiet >= quiet_limit and village_time.hour_of(round_no) in _DAY:
        _play(sparks.SPARKS, state, round_no, f"quiet for {quiet} hours")
    if json.dumps(state) != before:
        _save(state)


def view(round_no: int) -> dict:
    played = [{"round": e["round"], "text": e["text"]} for e in events.latest(20, kind="director")]
    return {"setting": defaults.DIRECTOR, "tension": tension.now(round_no),
            "quiet": tension.quiet_for(round_no), "played": played[::-1]}  # fmt: skip
