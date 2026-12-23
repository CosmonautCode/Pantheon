"""Letters from the other island, and what our answer does. Each is a template filled with their
real figures. One letter waits at a time, for a day and a half; no answer is an answer too.
"""

from __future__ import annotations

from typing import Any

from app.foundation.common_service import village_time
from app.foundation.common_service.models.tools import Refused
from app.foundation.database_service.repositories import town
from app.world.economy_service import get_economy_manager
from app.world.neighbour_service.functions import state as store
from app.world.neighbour_service.functions import treaties

__all__ = ["WAITS", "answer", "expire", "open_one"]

WAITS, REST = 36, 48  # hours a letter waits; hours between two letters
AID, DEMAND, GIFT = 120, 100, 150  # euros
REFUGEES, MOST = 2, 6  # people who come, and the most who ever do
_TEXT = {
    "refugees": "{governor} of {name} writes: {trouble}. {count} of our people have lost "
                "everything. Will you take them in?",
    "aid": "{governor} of {name} writes: we have food for {food} days and €{money} for {people} "
           "people. Will you send €{amount}?",
    "demand": "{governor} of {name} writes: our chest is low at €{money}, and your boat uses our "
              "water. Pay €{amount}, or pay tariffs on all it carries.",
    "trade": "{governor} of {name} proposes free trade: no tariffs, cheaper goods from the boat "
             "and better prices for yours.",
    "pact": "{governor} of {name} proposes a treaty of aid: when one island is in need, the other "
            "sends what it can.",
    "fishing": "{governor} of {name} asks to fish on your side of the water, and offers €10 a day "
               "to the Treasury for it.",
}  # fmt: skip
_TREATY = {"trade": "trade", "pact": "aid", "fishing": "fishing"}


def _choose(state: dict[str, Any]) -> str | None:
    """What they would write about now, the most pressing first."""
    character, trouble = state["governor"]["character"], state["trouble"]
    if trouble and not trouble["asked"] and character != "proud" and state["welcomed"] < MOST:
        return "refugees"
    if state["food"] < 5 and state["money"] < 300 and character != "proud":
        return "aid"
    if character == "greedy" and state["money"] < 700 and "trade" not in state["signed"]:
        return "demand"
    wants = next((k for k in ("trade", "fishing", "pact") if _TREATY[k] not in state["signed"]
                  and treaties.takes(state, _TREATY[k])), None)  # fmt: skip
    return wants if state["regard"] > -10 else None


def open_one(state: dict[str, Any], round_no: int) -> None:
    """They write, if they have a reason and have not just written."""
    if state["letter"] or round_no - state["last_letter"] < REST:
        return
    kind = _choose(state)
    if kind is None or kind in state.get("refused", {}) and (
        round_no - state["refused"][kind] < 5 * village_time.ROUNDS_PER_DAY
    ):  # fmt: skip
        return
    if kind == "refugees":
        state["trouble"]["asked"] = True
    amount = DEMAND if kind == "demand" else AID
    text = _TEXT[kind].format(
        governor=f"Speaker {state['governor']['name']}", name=state["name"],
        food=round(state["food"]),
        money=state["money"], people=state["people"], amount=amount, count=REFUGEES,
        trouble=(state["trouble"] or {}).get("words", ""),
    )  # fmt: skip
    state.update(last_letter=round_no, letter={"kind": kind, "text": text, "amount": amount,
                                               "until": round_no + WAITS})  # fmt: skip
    store.tell(state, round_no, "abroad_letter", f"A letter comes on the morning boat. {text}",
               letter=kind)  # fmt: skip


def _pay(state: dict[str, Any], amount: int, why: str) -> None:
    if get_economy_manager().treasury() < amount:
        raise Refused(f"The Treasury does not hold €{amount}.")
    get_economy_manager().pay("treasury", "mainland", amount, why)
    state["money"] += amount


def answer(state: dict[str, Any], yes: bool, round_no: int) -> str:
    """Act on our answer. Returns what the governor is told. Raises ``Refused``."""
    letter, name = state["letter"], state["name"]
    if letter is None:
        raise Refused("There is no letter to answer.")
    kind, amount = letter["kind"], letter["amount"]
    if yes and kind in ("aid", "demand"):
        _pay(state, amount, f"To {name}")
    state["letter"] = None
    if yes and kind in _TREATY:
        treaties.sign(state, _TREATY[kind], round_no)
        return f"You signed the treaty with {name}."
    if yes:
        store.change_regard(state, {"refugees": 30, "aid": 25, "demand": 5}[kind])
        if kind == "refugees":
            state["arrivals"] += REFUGEES
            state["welcomed"] += REFUGEES
            text = f"The island takes in {REFUGEES} people from {name}. They come on the next boat."
        elif kind == "aid":
            state["food"] += 6
            text = f"The Treasury sends €{amount} to {name}. They will not forget it."
        else:
            text = f"The Treasury pays {name} the €{amount} they demanded."
        store.tell(state, round_no, "abroad_answered", text, letter=kind)
        return text
    return _refuse(state, kind, round_no)


def _refuse(state: dict[str, Any], kind: str, round_no: int) -> str:
    name, proud = state["name"], state["governor"]["character"] == "proud"
    state.setdefault("refused", {})[kind] = round_no
    store.change_regard(state, (-20 if kind in ("refugees", "aid") else -8) * (2 if proud else 1))
    text = f"The island says no to {name}."
    if kind == "demand":
        state["tariff"] = 30
        text += " They put a tariff of 30% on what the boat carries."
    if kind == "aid" and "aid" in state["signed"]:
        treaties.end(state, "aid", round_no, by_us=True, why="They asked for help and got none.")
    store.tell(state, round_no, "abroad_answered", text, letter=kind)
    return text


def expire(state: dict[str, Any], round_no: int) -> None:
    """Nobody answered in time. With no governor there was nobody to ask, and they know it."""
    letter = state["letter"]
    if letter is None or round_no < letter["until"]:
        return
    if town.holder("mayor"):
        answer(state, False, round_no)
        return
    state["letter"] = None
    state.setdefault("refused", {})[letter["kind"]] = round_no
    store.tell(state, round_no, "abroad_answered", f"The letter from {state['name']} is returned: "
               "the island has no governor to answer it.", letter=letter["kind"])  # fmt: skip
