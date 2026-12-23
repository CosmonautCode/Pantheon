"""What happens to the Altis Federation from day to day. Its regard for us drifts back to +30 a
point a day. Now and then something happens there (the user's choices of 2026-12-23): a foreign
war, a good harvest, a shipping strike or a plague. Each is island news when it starts and ends,
and changes prices or help while it lasts.
"""

from __future__ import annotations

from random import Random
from typing import Any

from app.foundation.common_service import village_time
from app.foundation.database_service.repositories import world_state
from app.world.neighbour_service.functions import levels
from app.world.neighbour_service.functions import state as store
from app.world.neighbour_service.functions.altis_model import HOME

__all__ = ["EVENTS", "aid_terms", "day", "export_factor", "import_factor", "paid"]

# kind: (chance a day, shortest and longest days, news when it starts, news when it ends)
EVENTS: dict[str, tuple[float, int, int, str, str]] = {
    "war": (0.02, 6, 10, "Altis is at war with a power across the sea. Its ships are needed, "
            "so the boat costs more and its help comes later.", "Altis's war is over."),
    "harvest": (0.03, 4, 4, "Altis has a good harvest. Food from the boat is cheaper.",
                "Altis's harvest is sold. Food from the boat costs the usual price again."),
    "strike": (0.02, 2, 3, "The Altis dockers strike. The boat brings half its load, dearer.",
               "The Altis dockers are back at work."),
    "plague": (0.02, 5, 8, "A plague has broken out in Altis. Its medics are needed at home.",
               "The plague in Altis is over."),
}  # fmt: skip
_LOAD_KEY = "boat_load_share"  # read by the boat's unloading (village_service)


def _on(state: dict[str, Any], kind: str, round_no: int) -> bool:
    return state["events"].get(kind, 0) > round_no


def day(state: dict[str, Any], round_no: int, rng: Random) -> None:
    """Altis's day, changed in place: the drift home, and its events ending and starting."""
    regard = state["regard"]
    state["regard"] = regard + (1 if regard < HOME else -1 if regard > HOME else 0)
    for kind, until in list(state["events"].items()):
        if until <= round_no:
            del state["events"][kind]
            if kind == "war":
                state["war"] = None
            store.tell(state, round_no, "abroad_news", EVENTS[kind][4])
    for kind, (chance, low, high, start, _end) in EVENTS.items():
        if kind not in state["events"] and rng.random() < chance:
            state["events"][kind] = round_no + rng.randint(low, high) * village_time.ROUNDS_PER_DAY
            if kind == "war":
                state["war"] = {"levied": False, "armed": False}
            store.tell(state, round_no, "abroad_news", start)
    world_state.set_value(_LOAD_KEY, 0.5 if "strike" in state["events"] else 1)


def import_factor(state: dict[str, Any], round_no: int, food: bool) -> float:
    factor = 0.9 if "trade" in state["signed"] else 1.0
    factor *= 1.25 if _on(state, "war", round_no) else 1.0
    factor *= 1.15 if _on(state, "strike", round_no) else 1.0
    return factor * (0.85 if food and _on(state, "harvest", round_no) else 1.0)


def export_factor(state: dict[str, Any], round_no: int) -> float:
    factor = 1.1 if "trade" in state["signed"] else 1.0
    return factor * (0.85 if _on(state, "war", round_no) else 1.0)


def aid_terms(state: dict[str, Any], kind: str, round_no: int) -> tuple[float, int]:
    """What Altis's help of ``kind`` costs (a share of the usual price) and how many hours it takes
    to land, at our relation now and with its events and our treaty."""
    share, hours = levels.AID[levels.level_of(state["regard"])]
    share *= 0.8 if "aid" in state["signed"] else 1.0
    hours += 2 if _on(state, "war", round_no) else 0
    if kind == "medics" and _on(state, "plague", round_no):
        share, hours = share * 1.5, hours + 3
    return share, hours


def paid(cost: int) -> None:
    """We paid for its help: one flight more, and a little more regard."""
    state = store.load("altis")
    state.update(flights=state["flights"] + 1, paid=state["paid"] + cost)
    store.change_regard(state, 2)
    store.save(state)
