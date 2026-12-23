"""Treaties with another nation. A treaty is a law of ours, so a vote can repeal it like any other,
and then it is broken. Each law names its nation (a law from before Altis names none: Malden).

Malden: trade (no tariffs, imports 20% cheaper, exports 20% dearer), aid (each helps the other in
need) and fishing (they pay to fish our side). Altis: aid (its help a fifth cheaper) and trade
(imports 10% cheaper, exports 10% dearer); those prices are in ``altis.py``.
"""

from __future__ import annotations

from typing import Any

from app.foundation.database_service.repositories import town
from app.world.economy_service import get_economy_manager
from app.world.neighbour_service.functions import state as store

__all__ = ["ALTIS_KINDS", "KINDS", "daily", "end", "export_factor", "import_factor", "in_force",
           "kinds_of", "notice_broken", "sign", "takes"]  # fmt: skip

FISHING_PAY = 10  # euros a day
KINDS = {
    "trade": "Free trade with {name}: no tariffs between the islands.",
    "aid": "The islands help each other: when one is in need, the other sends what it can.",
    "fishing": "A fishing border: boats from {name} may fish on our side, and pay for it.",
}
ALTIS_KINDS = {
    "aid": "Help in need from {name}: its help costs a fifth less.",
    "trade": "Trade with {name}: goods from the boat 10% cheaper, ours sold 10% dearer.",
}
_NEEDS = {"trade": -10, "aid": 20, "fishing": -10}  # Malden: trade comes easy to Free Traders
_ALTIS_NEEDS = {"aid": 25, "trade": 50}  # Cooperative, Friendly
_WARY = 15  # and what a wary governor asks on top


def kinds_of(nation: str) -> dict[str, str]:
    return ALTIS_KINDS if nation == "altis" else KINDS


def in_force(nation: str = "malden") -> dict[str, int]:
    """The treaties with ``nation`` that hold now, and the law each is."""
    return {law["data"]["treaty"]: law["id"] for law in town.laws_of("treaty")
            if law["data"].get("nation", "malden") == nation}  # fmt: skip


def takes(state: dict[str, Any], kind: str) -> bool:
    """Whether they would sign this."""
    if state["id"] == "altis":
        return state["regard"] >= _ALTIS_NEEDS[kind]
    character = state["governor"]["character"]
    if character == "greedy" and kind == "aid":
        return False
    return state["regard"] >= _NEEDS[kind] + (_WARY if character == "wary" else 0)


def sign(state: dict[str, Any], kind: str, round_no: int) -> None:
    text = kinds_of(state["id"])[kind].format(name=state["name"])
    town.add_law(None, "treaty", text, {"treaty": kind, "nation": state["id"]}, round_no)
    state["signed"] = sorted({*state["signed"], kind})
    if kind == "trade" and "tariff" in state:
        state["tariff"] = 0
    store.change_regard(state, 15)
    store.tell(state, round_no, "treaty_signed", f"A treaty with {state['name']} is signed. {text}",
               treaty=kind)  # fmt: skip


def end(state: dict[str, Any], kind: str, round_no: int, *, by_us: bool, why: str) -> None:
    """It is broken by one side; the one who is left thinks less of the other."""
    law = in_force(state["id"]).get(kind)
    if law:
        town.end_law(law)
    state["signed"] = [k for k in state["signed"] if k != kind]
    if by_us:
        store.change_regard(state, -45 if state["governor"].get("character") == "proud" else -30)
        if kind == "trade" and state["id"] == "malden":
            state["tariff"] = 25
    store.tell(state, round_no, "treaty_broken", f"The {kind} treaty with {state['name']} is "
               f"broken. {why}", treaty=kind, by_us=by_us)  # fmt: skip


def notice_broken(state: dict[str, Any], round_no: int) -> None:
    """A treaty they signed is no longer our law: the village repealed it."""
    held = in_force(state["id"])
    for kind in [k for k in state["signed"] if k not in held]:
        end(state, kind, round_no, by_us=True, why="The village repealed it.")


def daily(state: dict[str, Any], round_no: int) -> None:
    """What the treaties in force bring each day."""
    if "fishing" in state["signed"] and state["money"] >= FISHING_PAY:
        state["money"] -= FISHING_PAY
        get_economy_manager().pay("mainland", "treasury", FISHING_PAY, "Fishing rights")


def import_factor(state: dict[str, Any], round_no: int) -> float:
    """On what the boat asks: it comes to us by way of their harbour."""
    factor = 0.8 if "trade" in state["signed"] else 1 + state["tariff"] / 100
    return factor * (1.3 if state["closed_until"] > round_no else 1.0)


def export_factor(state: dict[str, Any], round_no: int) -> float:
    """On what the boat pays us."""
    factor = 1.2 if "trade" in state["signed"] else 1 - state["tariff"] / 200
    return factor * (0.7 if state["closed_until"] > round_no else 1.0)
