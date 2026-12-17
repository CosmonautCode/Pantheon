"""Laws with teeth (plan 14 E14): which law an act breaks. A law that bans an action (at a place,
or everywhere) makes doing it a crime; a killing, arson and fraud are always crimes.

Doc 35 (the user's rule of 2026-12-16): nothing is charged by itself any more. Witnesses report
crimes (``witness.py``) and an officer must arrest the suspect (``arrest.py``). Complaints the
village filed itself before doc 35 keep the filer ``VILLAGE``.
"""

from __future__ import annotations

from app.foundation.database_service.repositories import town

__all__ = ["ACTION_EVENTS", "VILLAGE", "broken"]

VILLAGE = "village"  # the filer of the automatic complaints of older saves
ACTION_EVENTS = {  # the action named in a law: the event kinds that show it was done
    "punch": ("punched",), "shove": ("shoved",), "steal": ("stole",), "insult": ("insulted",),
    "vandalise": ("vandalised",), "break_in": ("broke_in",), "attack": ("attacked", "killed"),
    "kill": ("killed",), "fight": ("punched", "shoved", "attacked"),
}  # fmt: skip


def _bans() -> list[dict]:
    """Village-wide bans: ``law`` proposals that named an action (and maybe a place)."""
    found = []
    for law in town.active_laws():
        tool = (law["data"].get("tool") or "").strip().lower()
        if law["kind"] == "law" and tool in ACTION_EVENTS:
            found.append({"kinds": ACTION_EVENTS[tool], "place": law["data"].get("place"),
                          "text": law["text"]})  # fmt: skip
    return found


def broken(event: dict) -> str | None:
    """The law ``event`` breaks, or ``None``."""
    always = {"killed": "Killing a villager", "broke_curfew": "Breaking the curfew",
              "arson": "Arson", "fraud": "Insurance fraud"}  # fmt: skip
    if event["kind"] in always:
        return always[event["kind"]]
    for ban in _bans():
        if event["kind"] in ban["kinds"] and ban["place"] in (None, "", event["place"]):
            return ban["text"]
    return None
