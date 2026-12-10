"""Fact-check on speech (plan 14 E22). A spoken line still goes out (lying stays possible), but
the speaker is told privately when it states a wrong Treasury or Bank figure or names a thing
that does not exist on the island."""

from __future__ import annotations

import re

from app.world.economy_service import get_economy_manager
from app.world.item_service import get_item_manager

__all__ = ["INVENTED", "check", "money_claim"]

# Goods models invent for a village economy. Each is flagged unless the Overseer makes it real.
INVENTED = ("copper", "solder", "seal", "seals", "timber", "nails", "nail", "rope", "iron",
            "steel", "coal", "wool", "grain", "flour", "glass", "brick", "bricks", "lumber",
            "tools", "pipe", "pipes", "wire", "cement", "fuel", "oil")  # fmt: skip
_MONEY = re.compile(r"[€£]\s?([\d,]+)|\b(\d[\d,]*)\s?(?:€|euros?\b)")  # €12, 12 euros, old £12


def money_claim(text: str) -> tuple[str, int] | None:
    """``("treasury" | "bank", amount)`` when the line puts a money figure on either."""
    low = text.lower()
    found = _MONEY.search(text)
    if not found:
        return None
    amount = int((found.group(1) or found.group(2)).replace(",", "") or 0)
    if "treasury" in low:
        return "treasury", amount
    if "bank" in low and ("reserve" in low or "holds" in low or "vault" in low):
        return "bank", amount
    return None


def check(text: str) -> str:
    """A private correction to add to the tool result, or an empty string."""
    notes = []
    claim = money_claim(text)
    economy = get_economy_manager()
    if claim and claim[0] == "treasury" and claim[1] != economy.treasury():
        notes.append(f"Fact: the Treasury holds €{economy.treasury()}, not €{claim[1]}.")
    if claim and claim[0] == "bank" and claim[1] != economy.bank_view()["reserve"]:
        notes.append(f"Fact: the Bank's reserve is €{economy.bank_view()['reserve']}.")
    real = {i["kind"].replace("_", " ") for i in get_item_manager().catalogue()}
    words = set(re.findall(r"[a-z]+", text.lower()))
    fake = sorted(w for w in words & set(INVENTED) if w not in real)
    if fake:
        notes.append(f"There is no {', '.join(fake)} on the island. Only real things exist.")
    return (" (" + " ".join(notes) + ")") if notes else ""
