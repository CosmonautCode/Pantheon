"""Letters from Altis, every four to six days, and in a war sooner: what it asks, and what our
answer does to its regard (the user's choices of 2026-12-23). One letter waits at a time, for a
day and a half; no answer is a no. Altis's own treaties come as letters too.
"""

from __future__ import annotations

from random import Random
from typing import Any

from app.foundation.common_service.models.tools import Refused
from app.foundation.database_service.repositories import hall_store, town
from app.world.economy_service import get_economy_manager
from app.world.neighbour_service.functions import state as store
from app.world.neighbour_service.functions import treaties

__all__ = ["ARMS", "answer", "expire", "open_one"]

WAITS, WAR_REST = 36, 12  # hours a letter waits; hours between two letters in a war
ARMS = 4  # M16s in the war's shipment
# kind: (euros, who pays: "us" or "them", regard on a yes, regard on a no, the letter)
_KINDS: dict[str, tuple[int, str, int, int, str]] = {
    "war_levy": (120, "us", 10, -8, "Altis is at war. It asks every friend for €120 towards it."),
    "arms": (0, "", 5, 0, f"Altis offers {ARMS} M16 rifles, free, for the island's defence while "
             "the war lasts. They would be kept at the Government Hall for the governor."),
    "aid": (0, "", 0, 0, "Altis offers a treaty of help in need: its help would cost a fifth "
            "less."),
    "trade": (0, "", 0, 0, "Altis offers a trade treaty: goods from the boat 10% cheaper, and ours "
              "sold 10% dearer."),
    "levy": (80, "us", 8, -6, "Altis asks the island for €80 towards the boat and the helicopters "
             "it keeps for us."),
    "grant": (100, "them", 2, 0, "Altis offers the island a grant of €100 for its roads."),
    "survey": (0, "", 4, -4, "Altis asks to send a survey team to map the island's coast."),
}  # fmt: skip
_ORDINARY = ("levy", "grant", "survey")


def _choose(state: dict[str, Any], rng: Random) -> str | None:
    war = state["war"]
    if war and not war["levied"]:
        return "war_levy"
    if war and not war["armed"]:
        return "arms"
    for kind in ("aid", "trade"):
        if kind not in state["signed"] and treaties.takes(state, kind):
            return kind
    return rng.choice(_ORDINARY)


def open_one(state: dict[str, Any], round_no: int, rng: Random) -> None:
    """Altis writes, when the time has come (sooner in a war)."""
    if state["letter"]:
        return
    at_war = state["war"] and not (state["war"]["levied"] and state["war"]["armed"])
    due = state["last_letter"] + WAR_REST if at_war else state["next_letter"]
    if round_no < due:
        return
    kind = _choose(state, rng)
    if kind == "war_levy":
        state["war"]["levied"] = True
    elif kind == "arms":
        state["war"]["armed"] = True
    text = f"Chancellor {state['governor']['name']} of Altis writes: {_KINDS[kind][4]}"
    state.update(last_letter=round_no, next_letter=round_no + rng.randint(96, 144),
                 letter={"kind": kind, "text": text, "amount": _KINDS[kind][0],
                         "until": round_no + WAITS})  # fmt: skip
    store.tell(state, round_no, "abroad_letter", f"A letter comes from Altis. {text}",
               letter=kind)  # fmt: skip


def answer(state: dict[str, Any], yes: bool, round_no: int) -> str:
    """Act on our answer. Returns what the governor is told. Raises ``Refused``."""
    letter = state["letter"]
    if letter is None:
        raise Refused("There is no letter from Altis to answer.")
    kind = letter["kind"]
    amount, payer, up, down, _text = _KINDS[kind]
    economy = get_economy_manager()
    if yes and payer == "us" and economy.treasury() < amount:
        raise Refused(f"The Treasury does not hold €{amount}.")
    state["letter"] = None
    if yes and kind in ("aid", "trade"):
        treaties.sign(state, kind, round_no)
        return f"You signed the {kind} treaty with Altis."
    store.change_regard(state, up if yes else down)
    if not yes:
        text = "The island says no to Altis."
    elif payer == "us":
        economy.pay("treasury", "mainland", amount, f"To Altis: {kind.replace('_', ' ')}")
        text = f"The Treasury sends Altis €{amount}."
    elif payer == "them":
        economy.pay("mainland", "treasury", amount, "A grant from Altis")
        text = f"Altis sends the Treasury €{amount}."
    elif kind == "arms":
        hall_store.put("m16", ARMS)  # real items in the hall's store
        text = (f"{ARMS} M16 rifles from Altis are locked in the Government Hall. The governor "
                "decides who carries them.")
    else:
        text = "An Altis survey team comes to map the coast."
    store.tell(state, round_no, "abroad_answered", text, letter=kind)
    return text


def expire(state: dict[str, Any], round_no: int) -> None:
    """Nobody answered in time: a no, or with no governor, nobody to ask."""
    letter = state["letter"]
    if letter is None or round_no < letter["until"]:
        return
    if town.holder("mayor"):
        answer(state, False, round_no)
        return
    state["letter"] = None
    store.tell(state, round_no, "abroad_answered", "The letter from Altis is returned: the island "
               "has no governor to answer it.", letter=letter["kind"])  # fmt: skip
