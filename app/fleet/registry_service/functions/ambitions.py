"""What each built-in villager wants from life (plan 39, feature 1), from their persona. Some pull
in the same direction, and some cannot both come true.

The kinds are in ``sim/ambition_service/functions/kinds.py``.
"""

from __future__ import annotations

__all__ = ["AMBITIONS"]


def _a(kind: str, target: str, amount: int, why: str) -> dict:
    return {"kind": kind, "target": target, "amount": amount, "why": why}


AMBITIONS: dict[str, dict] = {
    "mira": _a("mastery", "medicine", 3, "nobody should die because I did not know enough"),
    "jonas": _a("mastery", "farming", 3, "this land should feed everyone, whatever the weather"),
    "odette": _a("mastery", "writing", 3, "someone must write down what is true about us"),
    "rex": _a("rival", "vince", 0, "people should trust the law more than a crook"),
    "tilly": _a("rival", "nell", 0, "the Kettle is the heart of this island, not the Anchor"),
    "nell": _a("rival", "tilly", 0, "the Anchor is where people belong, not some cafe"),
    "silas": _a("wealth", "", 1000, "I will be the richest person here, and respected for it"),
    "hugo": _a("wealth", "", 600, "with that much put by, ruin could never reach me"),
    "rosa": _a("wealth", "", 400, "the sea gives and takes, and I want to be ready"),
    "bram": _a("legacy", "radio_station", 0, "the truth should reach every ear on the island"),
    "crash": _a("legacy", "fire_station", 0, "one bad night could burn down all we have built"),
    "waffles": _a("legacy", "helipad", 0, "it is the next big piece of the grand plan"),
    "cyrus": _a("office", "governor", 0, "this village needs someone who can plan for it"),
    "vince": _a("place", "tavern", 0, "whoever runs the Anchor hears everything and owes nobody"),
    "agnes": _a("escape", "", 400, "I want to be gone before anyone digs too deep"),
    "moba": _a("marry", "crash", 0, "he is my person and I want everyone to know it"),
    "finch": _a("marry", "kodi", 0, "he laughs at my nonsense, so he is stuck with me"),
    "kodi": _a("mastery", "crafting", 3, "there should be nothing here that I cannot fix"),
}
